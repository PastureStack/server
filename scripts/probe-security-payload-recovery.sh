#!/bin/sh
# Isolated exact security-builder probe: real signed APT indexes and apt-helper, with one
# test-only payload transport fault. Never installs packages or changes sources.
set -eu
test "$#" -eq 0
. /etc/os-release
test "$ID:$VERSION_ID" = ubuntu:26.04
test -x /usr/lib/apt/apt-helper
test "$(dpkg-query -W -f='${Version}' apt)" = 3.2.1ubuntu0.1
scratch=$(mktemp -d /tmp/pst-native-payload.XXXXXX)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
package=libgcrypt20
version=$(awk -F= '$1 == "libgcrypt20" {print $2}' /probe/versions.lock)
test -n "$version"
awk -F '\t' -v v="$version" '$1 == "libgcrypt20" && $2 == v && NF == 5 {print}' /probe/approved.tsv >"$scratch/record"
test "$(wc -l < "$scratch/record")" -eq 1
expected_arch=$(cut -f3 "$scratch/record")
expected_size=$(cut -f4 "$scratch/record")
expected_sha=$(cut -f5 "$scratch/record")
snapshot=$(sed -n 's/^# snapshot=//p' /probe/approved.tsv)
printf '%s\n' "$snapshot" | grep -Eq '^[0-9]{8}T[0-9]{6}Z$'
printf '%s\n' "$expected_sha" | grep -Eq '^[a-f0-9]{64}$'
printf '%s\n' "$expected_size" | grep -Eq '^[1-9][0-9]*$'
test "$expected_arch" = "$(dpkg --print-architecture)"
printf '%s=%s\n' "$package" "$version" >"$scratch/versions.lock"
packages_before=$(dpkg-query -W -f='${Package}\t${Version}\t${db:Status-Status}\n' | sha256sum)
sources_before=$(find /etc/apt -type f -exec sha256sum {} + | LC_ALL=C sort | sha256sum)
mkdir "$scratch/bin"
cat >"$scratch/bin/apt-get" <<'SH'
#!/bin/sh
if test "$#" -eq 1 && test "$1" = --probe-wrapper; then
    printf 'PASTURESTACK_TEST_WRAPPER_BOUND\n'
    exit 0
fi
download=0; print_uris=0; target=0
for value do
    case "$value" in
        download) download=1 ;;
        --print-uris) print_uris=1 ;;
        libgcrypt20=*) target=1 ;;
    esac
done
if test "$download:$print_uris:$target" = 1:0:1; then
    printf 'forced\n' >>"$PASTURESTACK_NATIVE_FAULT_COUNT"
    echo '503 Service Unavailable (isolated payload fault)' >&2
    exit 100
fi
exec /usr/bin/apt-get "$@"
SH
chmod 0700 "$scratch/bin/apt-get"
test "$(PATH="$scratch/bin:$PATH" /bin/sh -c 'apt-get --probe-wrapper')" = PASTURESTACK_TEST_WRAPPER_BOUND
if PATH="$scratch/bin:$PATH" TMPDIR="$scratch" \
    PASTURESTACK_NATIVE_FAULT_COUNT="$scratch/fault-count" \
    PASTURESTACK_SECURITY_SNAPSHOT="$snapshot" \
    PASTURESTACK_APPROVED_SECURITY_RECORDS=/probe/approved.tsv \
    /bin/sh /probe/download.sh "$scratch/versions.lock" /etc/ssl/certs/ca-certificates.crt "$scratch/output" \
    >"$scratch/probe.log" 2>&1; then :; else cat "$scratch/probe.log" >&2; exit 1; fi
test "$(wc -l < "$scratch/fault-count")" -eq 1
grep -Fx "OFFICIAL_SECURITY_PAYLOAD_RECOVERED package=$package version=$version sha256=$expected_sha" "$scratch/probe.log" >/dev/null
grep -Fx 'UBUNTU_SECURITY_DEBS_VERIFIED packages=1' "$scratch/probe.log" >/dev/null
file="$scratch/output/$package.deb"
printf '%s  %s\n' "$expected_sha" "$file" | sha256sum -c - >/dev/null
test "$(wc -c < "$file")" -eq "$expected_size"
test "$(dpkg-deb -f "$file" Package)" = "$package"
test "$(dpkg-deb -f "$file" Version)" = "$version"
test "$(dpkg-deb -f "$file" Architecture)" = "$expected_arch"
test "$packages_before" = "$(dpkg-query -W -f='${Package}\t${Version}\t${db:Status-Status}\n' | sha256sum)"
test "$sources_before" = "$(find /etc/apt -type f -exec sha256sum {} + | LC_ALL=C sort | sha256sum)"
printf '{"status":"PASS_NATIVE_OFFICIAL_PAYLOAD_RECOVERY","scope":"security-package-builder","package":"%s","version":"%s","sha256":"%s","bytes":%s,"snapshot":"%s","forcedPayloadFailures":1,"actualAptHelper":true,"packageSetUnchanged":true,"aptSourcesUnchanged":true}\n' \
    "$package" "$version" "$expected_sha" "$expected_size" "$snapshot"
