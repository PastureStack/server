# Server v1.6.616

Published image: `ghcr.io/pasturestack/server:v1.6.616@sha256:9941d1c56b88514da9b982b9b79c04ef925be0b87af488adc7ddb1f9a71e17c9`.

Source commit: `515d50afd1cf0b54d2b079f51d27d29e90595a36`.

The release workflow passed its source, security, startup and restart checks before publishing this image. Deployment-specific acceptance is separate and is not claimed by these build results.

## Verified component inputs

Package immutable Engine 0.183.402, Web Console 1.6.249 and managed LB 0.9.38
(HAProxy 3.5.0, AWS-LC 5.15.0, Lua 5.4.8). Keep strict ordinary upgrade direction,
canonical v2 sidekick reads, primary listener ownership and narrowly scoped
native cleanup of historical sidekick port copies.

Actual QA showed Allocator reading removed historical ports and reserving them
again after cleanup. New scheduling requests now exclude physically removed
records only. Active/inactive ownership checks and the explicit release path
remain. No scheduler conflict exception or API/schema change is introduced.

Engine native gates executed 4,395 tests, zero failures/errors, one existing
platform-conditional skip and all 583 mandatory cases. Three new required cases
cover mixed live/historical ports, all-removed ports and explicit release. Actual
browser rollback, independent upgrade/finish, data, public traffic and Server
restart remain separate required QA evidence; source tests do not establish them.

Keep the reviewed Ubuntu official rsync and 28-package signed exact-byte mirror
recovery. Vendor-unfixed LOW/MEDIUM advisories, incomplete browser scan coverage
and 51 Moderate browser advisories remain tracked. AWS/KVM are outside this scope.

## Isolated native browser acceptance

The original failed rollback recovered using native lifecycle after the Engine
fixes. The same retained primary and sidekick resumed, mounted data remained,
and duplicate-port removal was verified from synchronous native execution logs.
No direct database repair or manual container start was used.

The published browser assets completed seven combined phases: baseline, upgrade,
rollback, an independent upgrade, finish, refresh and actual Server restart.
Four UI POST actions returned 202; no service PUT occurred. Primary and secondary
settings, previous configurations, mounted data and Docker ports were preserved.
Both containers ran at every phase; public HTTP/TCP passed. The same browser
session returned after restart with WebSocket 101. Unexpected browser errors,
failed requests and unhandled rejections were zero. Thirty mutations of the
actual evidence were rejected by the verifier.

An additional original LB 0.9.35 fixture displayed the correct 0.9.35-to-0.9.38
candidate in Stack and service views. Actual UI cancel, upgrade, finish and refresh
passed without service PUT. Runtime changed from HAProxy 3.4.8 to 3.5.0, with
public HTTP 200 and settings preserved. Eight mutations of its evidence were
rejected. Its disposable Stack was removed through native APIs; pre-existing
resources and volumes remained.

A separate ordinary downgrade attempt returned 422 InvalidOption without changing
the service. Independent certificate-verified HTTPS returned 200 with verify=0;
runtime reported AWS-LC 5.15.0 and Lua 5.4.8. Earlier sticky-session and certificate
rotation results retain their original scope, rather than being counted as
repeated within the new UI transactions.

All three existing QA Hosts and Agent 1.2.37 remained active. Persistent volumes,
runtime overrides, security settings and the preceding Server image/container
were retained. Production was neither accessed nor changed. This does not qualify
every sidekick topology, all system modules or complete browser dependency scan
coverage. Vendor-unfixed advisories and AWS/KVM retain the limits above.

## Upgrade and rollback

Use the numeric release tag in the installation guide. Back up the database and
all three named volumes; retain existing environment, performance, public origin
and security settings. Server replacement does not perform existing workload
upgrades. Complete or roll back each native service transaction explicitly.
To revert the management Server after a database migration, stop both versions
and restore the matching database/volume backup before starting the retained
previous image. Do not run both Servers against the same data volumes.
