# Server v1.6.613 candidate

Prepared source only; no Server image or release has been published.
No QA deployment is claimed here.

## Verified component inputs

### Managed load-balancer upgrades

Package Web Console 1.6.249, Engine 0.183.399 and managed LB 0.9.38 with
HAProxy 3.5.0 (stable), AWS-LC 5.15.0 and Lua 5.4.8. The 3.4 series remains
the separate upstream LTS branch; this does not label 3.5 as LTS.

The creation default (`lb.instance.image` / internal `.uuid`) and the public
update recommendation (`lb.instance.image.upgrade`) have separate purposes.
An old operator creation default must neither downgrade a newer managed LB nor
hide a newer published candidate. Explicit operator settings remain intact.
Custom repositories and digest pins are not silently replaced. Same-version
changes remain ordinary edits; native rollback remains a separate transaction.

The browser parses OCI identity and exact release versions, then reloads the
current service immediately before submitting a native upgrade. The Engine
independently rejects an ordinary managed LB downgrade and uses one captured
recommendation while selecting and upgrading environment services. It preserves
primary, nonempty secondary and previous launch configurations.

An unchanged image-only form sends no service PUT, including partial metadata
PUTs. Whitespace normalization and empty optional TLS controls must not change
persisted settings. Existing unused certificate selections are preserved;
intentional TLS removal and genuine configuration edits retain their behavior.

The LB controller detects changes to referenced API certificates and uses the
existing serialized apply/retry path. Failed, missing or ambiguous reads keep the
usable configuration; same-ID renewal does not require a service edit or restart.

## Build and verification

Component archives, commits and runtime SBOMs are verified before assembly.
The original Engine archive must expose the public upgrade recommendation;
merely injecting an environment variable cannot satisfy that producer contract.
Three LB values and both bundled Compose references must agree with the release.
Historical recipes and selectable image/Catalog history remain unchanged.

Ubuntu bootstrap CA bytes are updated to the reviewed official 20261130 package.
DBI uses the official 1.647-1ubuntu0.26.04.5 security package from the signed
December 3 snapshot, with its reviewed SHA256. It fixes the two tracked DBI
issues; SASL, util-linux and OpenSSL fixes also retire their matching pending
entries. The retired custom rsync build is replaced by the signed official Ubuntu
3.5.2 package, retaining local/incremental and bidirectional 3.4.1 protocol tests.
Twenty-six vendor-unfixed CVEs remain tracked with fresh official
Canonical OSV evidence and a December 10 review date. Engine snapshot and bounded Maven transport repairs
retain signature, TLS and checksum requirements; no checks are disabled.

Component unit tests, artifact scans, native CI and actual browser/runtime
acceptance have separate scopes. The earlier QA612/Web246/LB38 transactions
qualify their recorded secondary, mounted data, TLS, TCP, affinity and certificate
renewal results. They do not stand in for the new Web249/Engine398 regression.

## Upgrade and rollback

Back up the database and all three existing named volumes. Preserve environment
overrides, mounts, restart policy, AppArmor, no-new-privileges, origin, OIDC/MFA,
API Key permissions and the host's actual firewall backend. Retain the previous
Server image/container and matching database/volume backup; rollback may require
restoring matching data. Use system Stack and LB native upgrade transactions,
an independent rollback, then a new transaction for finish. Do not modify
production or remove its existing hotfix mounts without separate authorization.

The final Ubuntu overlay pins the December 3 signed security snapshot, including
OpenSSL 3.5.5-1ubuntu3.8 with its existing ABI. Older supplemental snapshots stay
independent and the offline installer refuses package additions or downgrades.
Unresolved vendor findings remain explicitly tracked; a newer package version is
not a claim that every OpenSSL advisory is fixed.

Engine native producer: `6d61ba1b479378429c8aace32fee838cdaa098f8`.
Protected merge/release: `38f039957b69eafee09a674d3041dd27d0c0495d` (identical full tree).
The two identities are intentionally recorded separately.

The canonical LB API now exposes persisted secondary launch configurations through the existing opt-in frozen schema merge. The six packaged role schemas retain their original methods, actions, and field restrictions. Engine 399 has five required regression cases for this contract; source CI is not a claim of live QA lifecycle completion.
