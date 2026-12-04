# Server v1.6.615

Published image: `ghcr.io/pasturestack/server:v1.6.615@sha256:1c465a0d48af7f93d790268514387361a54a0a15b4d2d6fdce92d718330be01f`.

Source commit: `91c8bf5fbb92498c969be47d4314eedd5fb3db9b`.

The release workflow passed its source, security, startup and restart checks before publishing this image. Deployment-specific acceptance is separate and is not claimed by these build results.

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

## Remaining QA issue

Native cleanup removed the historical sidekick port copies, but actual rollback
remained blocked. Allocator reads historical Port children and re-reserved their
removed records. Complete nonempty-sidekick UI acceptance is not claimed for 615.
Engine 402 excludes only physically removed ports from new scheduling requests,
retaining valid reservations and explicit historical-port release.
