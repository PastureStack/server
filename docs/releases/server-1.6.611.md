# Server v1.6.611

Refresh the affected runtime security components and bundle the matching
Catalog source. Existing operator settings, named volumes, firewall backend,
authentication and native workload process semantics are preserved.

## Verified component inputs

- Orchestration Engine 0.183.396: Go 1.27.4 Docker CLI 29.10.1, exact tested
  Docker Host 29.10.1 support and current bootstrap component defaults.
- Authentication Service 0.4.48, WebSocket Proxy 0.23.20, Host API 0.38.12,
  Webhook Automation 0.10.7, Host Provisioner 0.39.13 and Compose executor
  0.14.47 consume the reviewed security dependency rebuilds. CLI is 0.6.21.
- Agent wrapper 1.2.37 uses the published security base 0.3.11; Linux Node
  Agent binary 0.13.39 has independently verified archive and inner SHA256
  manifests. Its Windows archive is qualified separately from Windows runtime
  deployment, which is not claimed here.
- Managed Load Balancer Service 0.9.36 contains HAProxy 3.4.9 and AWS-LC
  5.15.0. Healthcheck 0.3.23 uses the separately maintained Ubuntu HAProxy
  branch; it is a different product from the managed application LB.
- Catalog source is pinned to
  `e7aa3a4f91be9b88f2d62ebdbdd89483b2bab8cb`. Seventeen new numeric revisions
  consume sixteen published security image coordinates, including Network
  Plugin Manager 0.8.26, Metadata 0.10.9, DNS 0.17.17, IPsec 0.14.46,
  Scheduler 0.8.26, Cron 0.6.3, NFS/EBS/EFS 0.11.2, Diagnostics 0.2.2,
  External DNS 0.8.2, ECR sync 3.1.7, Preloader 0.3.5 and Vault bridge 0.1.4.
  Existing historical revisions remain unchanged and selectable.
- Web Console 1.6.246, API Explorer 1.1.22 and Catalog Service 0.20.20 retain
  their previously reviewed artifacts. This release does not change their UI
  or authorization contracts.

Each updated compiled artifact uses its actual producer, archive SHA256 and
binary SHA256. A protected merge may have a different commit ID from the
compiled producer; their full trees are checked for equality. Source SBOMs,
actual artifact SBOMs, raw scans, qualified findings and deployment evidence
remain distinct.

## Security qualification

Available compatible official fixes block publication until applied. Applicable
Critical/High findings, fixable findings and secrets must pass the existing
release gates. Exact vendor-unfixed Low/Medium subjects remain tracked with
official evidence and review dates; they are not reported as fixed. OpenSSL
and Expat entries without compatible released fixes retain this boundary.

The Engine builder retains its frozen bootstrap and applies a separate signed,
installed-only current Ubuntu update. Native pip loader inventory and wheel
hashes qualify the two released urllib3 fixes; those advisories are not put in
the vendor-unfixed list. Linux header exclusions are confined to individually
reviewed builder subjects and do not claim that a Host kernel was repaired.

The Catalog release-target check rejects a stale but internally consistent
index, incomplete publication evidence and mismatched latest revision/image
coordinates. Its publication checks do not substitute for native workload
upgrade, rollback, finish or module functional acceptance.

## Upgrade and rollback

Back up the database and the three platform volumes, retain the current Server
image and preserve the actual Compose environment, volumes, restart policy and
security settings. Select `ghcr.io/pasturestack/server:v1.6.611` when the
immutable release has been published. Verify the released digest separately;
do not replace installation commands with a digest-only image reference.

The default bundled Catalog can initialize or recover an older default cache
without GitHub access. Explicit operator pins keep precedence; update an
intentional old pin through the supported setting workflow when adopting this
release. Confirm the required and indexed commits and both exact version APIs.
Do not rewrite Stack external IDs or database rows to simulate a migration.

Updating Server changes defaults; it does not replace existing Agent, LB or
system Stack containers. Upgrade those through their native actions, verify
the actual runtime version and functionality, then finish. Preserve a separate
rollback transaction and the previous launch configurations, mounts and data.
On a failed Server adoption, restore the retained image/configuration and
verified backup through the existing rollback procedure. Production deployment
and unrelated AWS/KVM acceptance are outside this QA release qualification.

## Storage template correction

Storage templates v0.11.3 (numeric revision 5) retain the published NFS/EBS/EFS driver v0.11.2 images and align the shared host/container volume root. The previous asymmetric bind could return a mountpoint that did not exist in Docker's host namespace. No existing directory or remote data is removed or moved. The release bundle preserves all old revisions and adds the three corrected exact revisions. Native NFS attachment, mounted-data and lifecycle acceptance must qualify this correction separately; AWS deployment is not inferred from NFS.

## Publication and scoped QA

Immutable image `ghcr.io/pasturestack/server:v1.6.611@sha256:1e6a3847b07bcf1617dc0d917537cf5ee6be62493f9a8ade914f2ef856a7aaee`. Producer `52b099ecd7265d31f35afbc3797ed4025daf4a7e`. QA8080 startup and restart passed; both phases completed 170 exact Catalog API reads. Default native system Stack and NFS/LB evidence is separate from the newly discovered Node 0.13.39 / Host API 0.38.12 admission mismatch. That mismatch is corrected in the prepared 1.6.612 release, not claimed fixed by 1.6.611.
