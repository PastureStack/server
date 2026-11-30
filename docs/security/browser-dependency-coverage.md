# Browser dependency coverage and pending runtime fixes

## Qualified scope

Server v1.6.612 contains Web Console 1.6.246. The published browser Trivy report
recognizes 94 npm identities, but discloses six unsupported vendor snapshots.
The independent 2026-11-30 OSV supplement verifies the original static archive
and all 126 delivered files, answers 99 queries and preserves three raw
related-upstream matches. This improves lookup without claiming full coverage.

Use the Web Console [advisory check and provenance map](https://github.com/PastureStack/web-console/blob/main/docs/security/browser-advisories.md).
It fails for missing/changed identities and incomplete query responses;
`--require-complete` rejects unresolved inventory or lookup gaps. The raw
OSV matches are not removed by this Server's operating-system VEX.

Remaining boundaries are Lato automated advisory indexing, Git advisory-index
completeness, noVNC embedded-module identity/license composition, fixed Sass
inputs, generated Webpack attribution and ambiguous addon app-tree ownership.
KVM and AWS native acceptance remain deferred. No runtime image, production
setting or existing service is changed by these documentation/lookup updates.

## Current unfixed distribution findings

On 2026-11-30, the 19 distinct CVEs below account for 55 exact installed-package
occurrences in the Server v1.6.612 vendor-pending report: 18 MEDIUM and one LOW.
Canonical's current Resolute source-package statuses still provide no compatible
published fix for these findings. Other source packages listed on the same CVE
page (for example FIPS, Node or firmware) do not establish the installed package's
status. Do not treat an unrelated `not-affected` entry as a Server remediation.

| CVE | Severity | Applicable source package | Canonical Resolute status |
| --- | --- | --- | --- |
| CVE-2026-102473 | MEDIUM | dash | deferred; no Resolute fix published |
| CVE-2026-102474 | MEDIUM | dash | deferred; no Resolute fix published |
| CVE-2026-107161 | MEDIUM | cyrus-sasl2 | deferred; no Resolute fix published |
| CVE-2026-67693 | MEDIUM | gnutls28 | deferred; no Resolute fix published |
| CVE-2026-88647 | MEDIUM | gnutls28 | deferred; no Resolute fix published |
| CVE-2026-88648 | MEDIUM | gnutls28 | deferred; no Resolute fix published |
| CVE-2026-95184 | MEDIUM | gnutls28 | deferred; no Resolute fix published |
| CVE-2026-95210 | MEDIUM | gnutls28 | deferred; no Resolute fix published |
| CVE-2026-78408 | MEDIUM | util-linux | needed; no Resolute fix published |
| CVE-2026-9538 | MEDIUM | perl | needed; no Resolute fix published |
| CVE-2026-121876 | MEDIUM | systemd | deferred; no Resolute fix published |
| CVE-2026-105712 | LOW | gnupg2 | needed; no Resolute fix published |
| CVE-2026-14739 | MEDIUM | libdbi-perl | needed; no Resolute fix published |
| CVE-2026-48962 | MEDIUM | libio-compress-perl, perl | needed; no Resolute fix published |
| CVE-2026-76642 | MEDIUM | util-linux | needed; no Resolute fix published |
| CVE-2026-78410 | MEDIUM | util-linux | needed; no Resolute fix published |
| CVE-2026-107493 | MEDIUM | openssl | needed; no Resolute fix published |
| CVE-2026-14740 | MEDIUM | libdbi-perl | needed; no Resolute fix published |
| CVE-2026-48959 | MEDIUM | libio-compress-perl, perl | needed; no Resolute fix published |

Each CVE links to Canonical's current record at
`https://ubuntu.com/security/cves/<CVE-ID>.json`. Recheck the exact source
package, release and fixed binary version before updating. A patch for another
Ubuntu release, an unqualified custom rebuild or a version-only guess does not
close these rows. Keep the raw scan, exact package/PURL ledger and upstream
status evidence separate. HIGH/CRITICAL, fixable and unregistered findings retain
the existing blocking rules.

The three supplementary browser matches are CVE-2025-1647 and CVE-2024-6485
(Bootstrap 3 JavaScript plugins) and CVE-2017-18635 (the upstream noVNC UI/status
consumer). They are separate applicability reviews: the deployed artifact uses
Bootstrap 5.3.8 JavaScript with Bootstrap 3 CSS only, and excludes that upstream
noVNC UI. The raw matches remain visible. These conclusions do not mark the
upstream package versions patched or close the remaining source-inventory gaps.
