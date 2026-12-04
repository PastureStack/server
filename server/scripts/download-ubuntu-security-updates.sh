#!/bin/sh
# APT authenticates the official archive only in the disposable Ubuntu build stage.
# Freeze the reviewed signed index so an exact version retired from the live
# index remains rebuildable. Keep native signature, TLS, date and SHA checks.
set -eu
test "$#" -eq 3 || { echo 'usage: download-security-updates LOCK TRUSTED_CA_BUNDLE OUTPUT' >&2; exit 2; }
lock=$1 trusted_ca=$2 output=$3
snapshot=${PASTURESTACK_SECURITY_SNAPSHOT:-20261123T000000Z}
approved=${PASTURESTACK_APPROVED_SECURITY_RECORDS:-}
printf '%s\n' "$snapshot" | grep -Eq '^[0-9]{8}T[0-9]{6}Z$' || { echo 'Invalid security snapshot' >&2; exit 2; }
. /etc/os-release
test "$ID:$VERSION_ID" = ubuntu:26.04
test -s "$lock"
test -s "$trusted_ca"
test ! -e "$output"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
mkdir -p "$tmp/lists/partial" "$tmp/download" "$output"
printf 'Types: deb\nURIs: https://snapshot.ubuntu.com/ubuntu/%s\nSuites: resolute-updates resolute-security\nComponents: main\nSigned-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg\n' "$snapshot" > "$tmp/security.sources"
apt_security_raw() {
    apt-get -o Dir::Etc::sourcelist="$tmp/security.sources" \
        -o Dir::State::lists="$tmp/lists" \
        -o Dir::Cache::pkgcache="$tmp/pkgcache.bin" -o Dir::Cache::srcpkgcache="$tmp/srcpkgcache.bin" \
        -o Dir::Etc::sourceparts=- -o Acquire::https::CaInfo="$trusted_ca" \
        -o Acquire::https::Verify-Peer=true -o Acquire::https::Verify-Host=true \
        -o Acquire::AllowInsecureRepositories=false -o APT::Get::AllowUnauthenticated=false \
        -o Acquire::ForceHash=sha256 \
        -o Acquire::Retries=5 "$@"
}
mirror=0
apt_security() {
    if test "$1" != update; then apt_security_raw "$@"; return; fi
    if apt_security_raw "$@" >"$tmp/update.log" 2>&1; then cat "$tmp/update.log"; return; fi
    # An unavailable transport may use another official origin, but only for
    # an independently reviewed exact package set. Signature/hash failures
    # never activate recovery, and the final runtime installer stays offline.
    if test -z "$approved" || test ! -s "$approved" ||
       ! grep -Fxq "# snapshot=$snapshot" "$approved" ||
       ! grep -Eq '50[0234]|timed out|Could not (connect|resolve)|Temporary failure resolving' "$tmp/update.log" ||
       grep -Eiq 'NO_PUBKEY|BADSIG|EXPKEYSIG|signature|Hash Sum mismatch|certificate verification' "$tmp/update.log"; then
        cat "$tmp/update.log" >&2; return 1
    fi
    cat >"$tmp/security.sources" <<'APT'
Types: deb
URIs: https://archive.ubuntu.com/ubuntu
Suites: resolute-updates
Components: main
Signed-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg

Types: deb
URIs: https://security.ubuntu.com/ubuntu
Suites: resolute-security
Components: main
Signed-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg
APT
    mirror=1
    apt_security_raw "$@"
}
apt_security update --error-on=any
printf 'lock-sha256\t%s\n' "$(sha256sum "$lock" | cut -d ' ' -f 1)" > "$output/manifest.tsv"
: > "$tmp/names"
architecture=$(dpkg --print-architecture)
while IFS= read -r entry || test -n "$entry"; do
    case "$entry" in ''|'#'*) continue;; esac
    package=${entry%%=*}; version=${entry#*=}
    printf '%s\n' "$package" | grep -Eq '^[a-z0-9][a-z0-9+.-]*$'
    case "$version" in ''|*[!a-zA-Z0-9.:+~_-]*) exit 1;; esac
    test "$package" != "$version"
    if grep -Fxq "$package" "$tmp/names"; then echo 'Duplicate locked package' >&2; exit 1; fi
    printf '%s\n' "$package" >> "$tmp/names"
    # --print-uris exposes the SHA-256 from the authenticated Packages index.
    apt_security --print-uris download "$entry" > "$tmp/uri"
    test "$(wc -l < "$tmp/uri")" -eq 1
    if test "$mirror" -eq 1; then
        grep -Eq "^'https://(archive|security)\.ubuntu\.com/ubuntu/pool/" "$tmp/uri"
    else
        grep -F "'https://snapshot.ubuntu.com/ubuntu/$snapshot/" "$tmp/uri" >/dev/null
    fi
    digest=$(awk '{for(i=1;i<=NF;i++) if($i ~ /^SHA256:/) print substr($i,8)}' "$tmp/uri")
    if printf '%s\n' "$digest" | grep -Eq '^[0-9a-f]{64}$'; then :; else
        echo "Authenticated index did not provide exactly one SHA256 for $entry" >&2
        exit 1
    fi
    expected_size= expected_arch=
    if test -n "$approved"; then
        test -s "$approved"
        grep -Fxq "# snapshot=$snapshot" "$approved"
        awk -F '\t' -v p="$package" -v v="$version" \
            '$1 == p && $2 == v && NF == 5 { print }' "$approved" >"$tmp/approved"
        test "$(wc -l < "$tmp/approved")" -eq 1 || { echo 'Unreviewed or duplicate package record' >&2; exit 1; }
        expected_arch=$(cut -f3 "$tmp/approved")
        expected_size=$(cut -f4 "$tmp/approved")
        test "$digest" = "$(cut -f5 "$tmp/approved")" || { echo 'Authenticated index differs from reviewed bytes' >&2; exit 1; }
        case "$expected_size" in ''|*[!0-9]*) exit 1;; esac
        test "$(awk '{print $3}' "$tmp/uri")" = "$expected_size"
    fi
    if (cd "$tmp/download" && apt_security download "$entry") >"$tmp/download.log" 2>&1; then
        cat "$tmp/download.log"
    else
        download_status=$?
        # A signed index being reachable does not establish payload availability.
        # Recover only reviewed bytes from another official pool; keep the
        # authenticated index, version and all subsequent package checks.
        if test -z "$approved" || test -z "$expected_size" || test -z "$expected_arch" ||
           ! grep -Eq '404|50[0234]|timed out|Could not (connect|resolve)|Temporary failure resolving' "$tmp/download.log" ||
           grep -Eiq 'NO_PUBKEY|BADSIG|EXPKEYSIG|signature|Hash (Sum )?mismatch|certificate verification|certificate.*(failed|invalid)' "$tmp/download.log"; then
            cat "$tmp/download.log" >&2; exit "$download_status"
        fi
        authenticated_uri=$(cut -d "'" -f2 "$tmp/uri")
        case "$authenticated_uri" in
            "https://snapshot.ubuntu.com/ubuntu/$snapshot/"*) pool=${authenticated_uri#"https://snapshot.ubuntu.com/ubuntu/$snapshot/"} ;;
            https://archive.ubuntu.com/ubuntu/*) pool=${authenticated_uri#https://archive.ubuntu.com/ubuntu/} ;;
            https://security.ubuntu.com/ubuntu/*) pool=${authenticated_uri#https://security.ubuntu.com/ubuntu/} ;;
            *) echo 'Untrusted authenticated package origin' >&2; exit 1 ;;
        esac
        case "$pool" in pool/main/*) ;; *) echo 'Untrusted official pool path' >&2; exit 1 ;; esac
        case "$pool" in *'..'*|*'?'*|*'#'*|*'\\'*) echo 'Unsafe official pool path' >&2; exit 1 ;; esac
        recovered=0
        for origin in https://archive.ubuntu.com/ubuntu https://security.ubuntu.com/ubuntu; do
            # This directory is newly owned by this invocation; failed APT
            # downloads must not leave a second partial package for adoption.
            rm -f "$tmp/download/"*.deb
            if /usr/lib/apt/apt-helper \
                -o Acquire::https::CaInfo="$trusted_ca" \
                -o Acquire::https::Verify-Peer=true -o Acquire::https::Verify-Host=true \
                -o Acquire::AllowInsecureRepositories=false -o APT::Get::AllowUnauthenticated=false \
                -o Acquire::ForceHash=sha256 -o Acquire::Retries=2 \
                -o Acquire::https::Timeout=30 -o Acquire::http::Timeout=30 \
                download-file "$origin/$pool" "$tmp/download/recovered.deb" "SHA256:$digest" \
                >"$tmp/pool.log" 2>&1; then
                recovered=1; break
            fi
            if ! grep -Eq '404|50[0234]|timed out|Could not (connect|resolve)|Temporary failure resolving' "$tmp/pool.log" ||
               grep -Eiq 'NO_PUBKEY|BADSIG|EXPKEYSIG|signature|Hash (Sum )?mismatch|certificate verification|certificate.*(failed|invalid)' "$tmp/pool.log"; then
                cat "$tmp/pool.log" >&2; exit 1
            fi
        done
        test "$recovered" -eq 1 || { cat "$tmp/pool.log" >&2; exit 1; }
        printf 'OFFICIAL_SECURITY_PAYLOAD_RECOVERED package=%s version=%s sha256=%s\n' "$package" "$version" "$digest"
    fi
    set -- "$tmp/download/"*.deb
    test "$#" -eq 1
    test -f "$1"
    printf '%s  %s\n' "$digest" "$1" | sha256sum -c -
    if test -n "$approved"; then test "$(wc -c < "$1")" -eq "$expected_size"; fi
    test "$(dpkg-deb -f "$1" Package)" = "$package"
    test "$(dpkg-deb -f "$1" Version)" = "$version"
    arch=$(dpkg-deb -f "$1" Architecture)
    case "$arch" in "$architecture"|all) ;; *) exit 1;; esac
    if test -n "$approved"; then test "$arch" = "$expected_arch"; fi
    mv "$1" "$output/$package.deb"
    printf '%s\t%s\t%s\t%s\t%s.deb\n' "$package" "$version" "$arch" "$digest" "$package" >> "$output/manifest.tsv"
done < "$lock"
test -s "$tmp/names"
printf 'UBUNTU_SECURITY_DEBS_VERIFIED packages=%s\n' "$(wc -l < "$tmp/names")"
