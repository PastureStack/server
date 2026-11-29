# Server v1.6.612

Published image: `ghcr.io/pasturestack/server:v1.6.612@sha256:d008a0db43e4cc52ebb3d5a3d0d497c2768b484dd1bb40bb98a3b7d17b153147`.

Source commit: `5e6029ea7f5b320bdb5f408f397299512ac8f46f`.

The release workflow passed its source, security, startup and restart checks before publishing this image. Deployment-specific acceptance is separate and is not claimed by these build results.

## Verified component inputs

Correct the Linux Node / Host API producer pairing discovered during the
security cohort's real three-host QA. Node 0.13.39 installed alongside Host API
0.38.12 still admitted only 0.38.11, so a Host could appear active while its
Host API process never started. Node 0.13.40 explicitly admits 0.38.12 and the
release gate exercises the independently published, checksum-pinned producer.
Engine 0.183.397 selects that package through the normal authenticated installer.
Agent wrapper 1.2.37 and its security base 0.3.11 remain unchanged.

Server assembly verifies the required Host API version by running the verified
Node executable; wrong/missing contracts and command failures reject packaging.
There is no legacy fallback, direct database write or runtime patch.

This release retains the security cohort and bundled Catalog from 1.6.611:
Catalog pin e7aa3a4f91be9b88f2d62ebdbdd89483b2bab8cb, storage template revision 5
with matching host/container volume roots, LB 0.9.36 / HAProxy 3.4.9 / AWS-LC
5.15.0, and all historical revisions. Web Console 1.6.246 and authentication,
origin, MFA and API Key authorization behavior are unchanged.

## Verification boundaries

Node's native Linux producer test passed seven cases against actual Host API
0.38.12. The Server package verifier passed the matching contract and negative
controls on Linux. Engine's complete native JDK 25 and required CodeQL checks
passed; exact artifact evidence belongs to its own release. Server deployment
and affected native/UI workflow acceptance remain separate from component CI.

The 1.6.611 QA receipts separately qualify Default system Stack native upgrade,
independent rollback/finish/restart, NFS cross-host writes and data retention,
Diagnostics reporting, Overlay/DNS/Metadata/strict TLS, and LB 35 to 36 browser
upgrade with a real nonempty secondary. They are not a claim that all optional
modules or every protocol/topology passed. AWS and KVM remain deferred.

## Upgrade and rollback

Back up the database and all three named volumes. Preserve operator environment,
named mounts, restart policy, AppArmor, HTTPS origin, OIDC/MFA and the selected
firewall backend. Use a newly published immutable Server tag; retain the previous
image/container and matching database/volume backup. A database rollback may
require restoring matching data. Upgrade separate system Stacks and LB through
their native transactions and preserve rollback until their own probes pass.
Do not remove production hotfix mounts until separately authorized deployment
and validation. This work does not access or modify production.
