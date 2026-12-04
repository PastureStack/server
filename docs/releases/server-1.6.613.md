# Server v1.6.613

Published image: `ghcr.io/pasturestack/server:v1.6.613@sha256:0679aa980d27a01c0a11d6d58436f78795d8426cf48f566c8c42900ef37c5702`.
Source commit: `e7b0fa210e5d4eb0dd281e5924d9d94ee1caf0d3`.

## Verified component inputs

Engine 0.183.399, Web Console 1.6.249, managed LB 0.9.38 (HAProxy 3.5.0,
AWS-LC 5.15.0, Lua 5.4.8), Agent 1.2.37 and Catalog Service 0.20.20.
The native release workflow passed source/security checks and clean-volume
startup/restart before publication. These are build results, not UI lifecycle
acceptance. [Original workflow](https://github.com/PastureStack/server/actions/runs/47245078409).

### Known v2 readback limitation

Engine 399 exposes persisted LB sidekicks through the typed core and frozen v1
schemas, but the v2-beta user authorization overlay still removes the canonical
field. Nonempty sidekick preservation through the browser requires Engine 400
and its matching Server update. The pre-submit QA guard stopped before any UI
upgrade; no complete Web249 lifecycle PASS is claimed for Server613.

The creation default and packaged update recommendation are independent. Ordinary
managed LB upgrades reject older versions; custom images and digest pins retain
their boundaries. Runtime LB services still need their own native transactions.

This release includes official rsync 3.5.2+ds1-2ubuntu0.26.04.1 and the reviewed
SASL, DBI, Perl, util-linux and OpenSSL security packages. Twenty-six vendor-unfixed
LOW/MEDIUM advisories remain tracked (62 exact package rows); browser dependency
coverage remains incomplete. A package upgrade does not claim all CVEs fixed.

Preserve all three named volumes, operator environment/runtime protections and
the previous Server image/container. Back up matching database and volume data;
rollback may require restoring matching data. No production acceptance is claimed.
