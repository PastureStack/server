# Server v1.6.617

Published image: `ghcr.io/pasturestack/server:v1.6.617@sha256:035a6cbbf185f2dc2b4058539997a668d8b006b93f486cb78190c009e1abcfab`.

Source commit: `c4c31fb6bdafc4a28304c1e620c6d5fc2d5bb1b6`.

The release workflow passed its source, security, startup and restart checks before publishing this image. Deployment-specific acceptance is separate and is not claimed by these build results.

## Verified component inputs

Web Console source `44d51cb3492964f45dddeb74634334ac8057ec90`; release tag target `20903992b12b3e93adb0be9bd222b5ff82b980f4`.

Packages Web Console 1.6.250 with the unchanged Engine 0.183.402, Agent 1.2.37,
Catalog Service 0.20.20 and managed LB 0.9.38. The published image and original
security artifacts identify the exact source, UI archive, lock and runtime BOM.

## Browser dependency repair

Glob 14.0.6 fixes CVE-2026-137196 and supersedes affected traversal-cancellation
releases. Terser 5.51.3 fixes CVE-2026-140012. For compatibility with Ember's
native consumers, Minimatch 10.2.6 uses reproducible source backports of the
official CVE-2026-118764 and CVE-2026-140006 fixes. All six installed copies are
verified before the source build; no running container is patched. Original npm
findings and exact backport qualification remain separate release artifacts.

Actual compiler traces replace fixed Sass ownership. Webpack-generated entry and
runtime code have explicit package owners and hashes. The retained pagination
template is attributed by its actual compiled block. All eleven embedded noVNC
modules have source hashes and distinct retained license notices. Delivered
archive members and embedded-source components are counted separately.

The producer verifies two identical original archives and BOMs, official security
cases, native dependency consumers, schema and artifact-bound advisory queries.
Inventory completeness does not erase Lato/PositionCalculator index limitations.
Related-upstream Bootstrap/noVNC matches retain their raw results and exact
source applicability boundaries. KVM and AWS remain outside this repair.

Signed Ubuntu recovery also covers an authenticated index followed by a missing
or temporarily unavailable package payload. Only another official Ubuntu pool
may supply the already reviewed exact bytes; hash, TLS, signature, version or
architecture failures remain blocking. Runtime package installation stays offline.

## Upgrade and rollback

Follow the normal Server upgrade guide. Preserve environment overrides, named
volumes, restart/security options and the previous immutable image. This release
does not change OIDC/MFA, API authorization, firewall modes or saved service images.
Restore the preceding Server image with the existing volumes if UI validation
fails; do not reset the database or replace healthy system services for this UI
build repair. Release gates and actual QA deployment evidence are separate.

## Verified result and remaining boundaries

The original native build and clean start/restart gates passed. Release evidence
retains the unmodified scan, exact qualifications and vendor-pending ledger.
The native payload-recovery probe used actual signed APT indexes and apt-helper,
injected one transport 503 and recovered the same approved bytes without
installing packages or changing APT configuration.

Trivy recognizes all 96 npm identities; six vendored snapshots remain outside
its native package lookup. The original Trivy coverage stays incomplete. The
separate artifact-bound advisory report supplements it with 101 answered
queries and retains all matches without applying OS VEX.

The Web Console inventory covers 126 delivered files, 228 top-level runtime
components and eleven separately retained embedded-source modules. All 101
advisory queries completed. Three related-upstream Bootstrap/noVNC matches retain
their exact source-consumer applicability boundaries. Lato lacks an established
supported automated advisory identity; the answered PositionCalculator Git query
does not attest exhaustive repository indexing. These two index limitations keep
full advisory coverage false despite complete source ownership.

Original native npm output retains ten Moderate meta-package findings rooted in
the two independently byte-qualified official Minimatch source fixes, with zero
High/Critical findings. No raw scanner output or package version was rewritten.
Unknown advisories and mismatched bytes remain blocking.

QA used a real authenticated browser for wide/narrow Stack pages, account listing,
refresh and an actual Server restart. The same cookie remained authenticated,
WebSocket handshakes returned 101 before and after, and delivered JS/CSS matched
the original archive. Page/console/API/request errors and unhandled rejections
were zero. Three QA Hosts/Agents remained active, and persistent configuration,
security options, volumes and the previous Server rollback image were preserved.
This is affected-build acceptance, not a requalification of unrelated workload,
AWS, KVM, role or OIDC workflows. Production was not accessed.

The Node-only producer had no Ruby before or after. The runner host still carries
unactivated Ruby 3.2 SDK/system packages whose exact four-CVE Onigmo backport
status is not qualified. Newer 3.3.14, 3.4.13 and 4.0.10 SDKs exceed the official
fixed releases. Container absence is not a claim that every host SDK is patched.
