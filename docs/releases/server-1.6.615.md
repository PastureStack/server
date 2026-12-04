# Server v1.6.615 candidate

Prepared source only; publication and deployment are pending.

## Verified component inputs

Package immutable Engine 0.183.401, Web Console 1.6.249 and managed LB0.9.38
(HAProxy3.5.0, AWS-LC5.15.0, Lua5.4.8). Keep canonical v2 sidekick readback,
native image-only upgrade without service PUT, strict ordinary upgrade direction
and the existing creation default/update recommendation separation.

The historical LB service-update listener copied primary published ports onto
sidekicks. On rollback the retained sidekick could not reserve ports already held
by its running primary. Listener updates now target only the primary. Before
sidekick start, native port lifecycle removes only undeclared exact published
duplicates within the same managed LB/account/service/deployment-unit and
matching canonical config version. Preserve independently declared/internal
ports, snapshots and normal scheduler conflicts. No direct database changes.

The Engine gate requires all580 mandatory cases, including12 new ownership and
repair cases. Browser acceptance separately requires actual sidekick rollback,
independent upgrade/finish, preserved data/settings, public HTTP/TCP and Server
restart. Unit or component publication evidence does not establish those results.

Keep the reviewed Ubuntu official rsync and28-package signed, exact-byte mirror
recovery, previous images and protections.26 vendor-unfixed LOW/MEDIUM advisories
(62 exact package rows), incomplete browser dependency coverage and51 Moderate
browser advisories remain tracked. AWS/KVM are outside this affected scope.
