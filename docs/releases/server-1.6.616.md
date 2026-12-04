# Server v1.6.616 candidate

Prepared source only; publication and deployment are pending.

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
