#!/bin/sh
set -eu

expected_version=3.5.2+ds1-2ubuntu0.26.04.1
test "$(dpkg-query -W -f='${Version}' rsync)" = "$expected_version"
test "$(dpkg-query -W -f='${Architecture}' rsync)" = amd64
# Ubuntu's container dpkg profile excludes docs and manpages.
integrity="$(dpkg --verify rsync)"
unexpected="$(printf '%s\n' "$integrity" | sed -E \
  '/^missing[[:space:]]+\/usr\/share\/doc\/rsync\//d; /^missing[[:space:]]+\/usr\/share\/man\/man[15]\/(rrsync|rsync|rsync-ssl|rsyncd\.conf)\.[15]\.gz$/d')"
if [ -n "$unexpected" ]; then
  printf '%s\n' "$unexpected" >&2
  exit 1
fi
rsync --version | grep -F 'version 3.5.2 ' >/dev/null
fixture="$(mktemp -d)"
trap 'rm -rf "$fixture"' EXIT HUP INT TERM
mkdir "$fixture/source" "$fixture/dest"
printf '%s\n' 'original content' >"$fixture/source/data"
chmod 640 "$fixture/source/data"
ln "$fixture/source/data" "$fixture/source/hardlink"
ln -s data "$fixture/source/link"
rsync -azH "$fixture/source/" "$fixture/dest/"
cmp "$fixture/source/data" "$fixture/dest/data"
test "$(readlink "$fixture/dest/link")" = data
test "$(stat -c '%a' "$fixture/dest/data")" = 640
test "$(stat -c '%i' "$fixture/dest/data")" = "$(stat -c '%i' "$fixture/dest/hardlink")"
printf '%s\n' 'valid incremental update' >>"$fixture/source/data"
printf '%s\n' 'outdated destination file' >"$fixture/dest/stale"
rsync -azHc --no-whole-file --delete --min-size=1 --max-size=1m "$fixture/source/" "$fixture/dest/"
cmp "$fixture/source/data" "$fixture/dest/data"
test ! -e "$fixture/dest/stale"
if test "$#" -gt 0; then
    test "$#" -eq 1
    peer=$1
    test -x "$peer"
    "$peer" --version | grep -F 'version 3.4.1 ' >/dev/null
    printf '#!/bin/sh\nshift\nexec "$@"\n' > "$fixture/pipe-shell"
    chmod 700 "$fixture/pipe-shell"
    for protocol in default 31; do
    for direction in new-to-old old-to-new; do
        sender=rsync receiver=$peer
        if test "$direction" = old-to-new; then sender=$peer receiver=rsync; fi
        destination="$fixture/$direction-$protocol"
        mkdir "$destination"
        set --
        if test "$protocol" != default; then set -- --protocol=31; fi
        # Real wire protocol over local pipes; no SSH, network, or host daemon.
        "$sender" -azHc "$@" --rsh="$fixture/pipe-shell" \
            --rsync-path="$receiver" "$fixture/source/" "fixture:$destination/"
        cmp "$fixture/source/data" "$destination/data"
        test "$(readlink "$destination/link")" = data
        test "$(stat -c '%a' "$destination/data")" = 640
        test "$(stat -c '%i' "$destination/data")" = "$(stat -c '%i' "$destination/hardlink")"
    done
    done
    printf '%s\n' 'PASS: rsync 3.5.2 / 3.4.1 bidirectional default and protocol-31 compatibility'
fi
printf '%s\n' "PASS: rsync $expected_version Ubuntu package, local compressed copy and incremental sync"
