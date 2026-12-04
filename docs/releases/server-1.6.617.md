# Server v1.6.617 candidate

This source candidate is not a published Server image or deployment result.
The normal build, security and clean startup/restart checks must complete first.

## Verified component inputs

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
