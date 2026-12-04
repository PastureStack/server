# PastureStack Server

Server packages the orchestration engine, web console, node agent,
authentication service, proxy, catalog, and database into a Docker image for
managing environments, hosts, stacks, services, containers, storage, and networking.

PastureStack is an independent community effort to preserve and modernize the
Rancher 1.6 ecosystem. It is not affiliated with Rancher Labs or SUSE.
This fork of [`rancher/rancher`](https://github.com/rancher/rancher) preserves
upstream history, authorship, licenses, and notices.

<a id="current-release"></a>

## Current release

[Server v1.6.613](https://github.com/PastureStack/server/releases/tag/v1.6.613)
packages Engine `v0.183.399`, Web Console `1.6.249`, Compose `0.14.47`,
Host API `0.38.12`, Agent wrapper `v1.2.37` and optional Bridge `0.2.37`.
It includes the reviewed
Go 1.27.4 and Ubuntu security rebuilds. Linux Node `v0.13.40` admits the
checksum-verified Host API `0.38.12`; packaging verifies this executable producer
contract. Existing Hosts must adopt the new Node package through the normal
authenticated Agent bootstrap before that runtime pairing is accepted.

Catalog Service `v0.20.20` loads the verified bundled Catalog and retains
historical revisions. Storage revision 5 aligns the NFS/EBS/EFS host and
container volume roots without moving data. Managed LB `v0.9.38` contains
HAProxy `3.5.0` and AWS-LC `5.15.0`. Existing system services require their
native upgrade transactions; replacing the Server image alone does not update
their saved launch configurations.

Matching default Catalog sources recover an empty cache or older index without
GitHub access. Explicit operator URL, branch and pin overrides remain intact.
See the [release note](docs/releases/server-1.6.613.md),
[Catalog and lifecycle upgrade guide](docs/upgrades/README.md) and
[compatibility contract](COMPATIBILITY.md). Publication, API version resolution,
browser submission and actual workload acceptance are separate evidence.

Server 613 repairs frozen v1 LB sidekick schemas. Its v2-beta authorization
overlay still omits the canonical field; nonempty sidekick preservation through
the browser requires the update below and actual deployment verification.

## Prepared update

Server `v1.6.614` is a prepared source candidate, not a published image.
It packages Web Console `1.6.249`, Engine `v0.183.400` and managed LB `v0.9.38`
with HAProxy `3.5.0` (stable), AWS-LC `5.15.0` and Lua `5.4.8`.
The creation default and the upgrade recommendation are independent. Ordinary
managed LB updates only move to a newer version; explicit rollback and historical
version selection remain available. Custom images and digest pins are preserved.

The update exposes canonical secondary configurations through the actual v2-beta
read-only authorization projection. Image-only browser upgrades use the native
action without service PUT, preserving
custom configuration, stored certificate selections and primary/secondary rollback
snapshots. API certificate renewal uses the controller's existing apply/retry path.

Installation examples continue to use the published release until this candidate
passes the native release workflow and its image is read back.
See the [candidate scope](docs/releases/server-1.6.614.md),
[Catalog and lifecycle upgrade guide](docs/upgrades/README.md) and
[compatibility contract](COMPATIBILITY.md). Component publication, API resolution,
browser submission and live workload acceptance are separate evidence.

## Component capabilities

Browser users can select an environment by name and review switching context or
setting their own default environment. These client/session and account-preference
changes require human confirmation; the fixed-profile Bridge hands off to the
browser. They do not create Engine processes or prove workload completion.

Hosts support human-reviewed scheduling activation/deactivation without stopping
workloads or removing Hosts. Optional AI collaboration retains native roles,
API Key limits and four independent default-off settings; see the
[acceptance boundaries](docs/ai-collaboration.md#workload-retirement-limitation).
Deployment-specific acceptance remains separate from these release checks.

Personal API Keys remain available without an accessible environment.
See the [Host guide](docs/hosts/README.md) before enrolling a host.

## API Keys

Choose allow-by-default with deny exceptions, or deny-by-default with allow
exceptions, with optional expiry. Without exceptions these retain full or closed
access. Search for resource names; the editor and reviewed changes include a
resource-by-operation policy matrix, not an extra grant of authority. The maximum
access is the Key owner's current account/environment RBAC, including live
membership checks; a Key never grants an additional role. Existing legacy Keys
are not automatically narrowed on upgrade.
New Key secrets are shown once at creation and are not returned by later lists or
details. Per-Key audit separates authorization, the HTTP response and any later
job/stream completion. A successful WebSocket upgrade is recorded as a successful
HTTP `101` handshake, not as proof of the stream's later completion.
Environment-Key audit rechecks live Engine access in
Engine-verified project contexts; a caller-supplied project header is not a grant.
Delegated terminal/log access requires the verified Host API audit capability
and a compatible Linux Node Agent lifecycle. Open a Key's audit from its action
menu. See the [API Key guide](docs/api-keys.md) for policy and audit contracts.
Maintained CLI `0.6.21` propagates rejected requests as nonzero errors. Legacy `0.6.14` can silently exit zero; see [client compatibility](COMPATIBILITY.md#maintained-cli-error-reporting) and check HTTP status explicitly for automation.

## Optional AI collaboration

The Web Console supports scoped resource discovery and basic Stack, Service and
Container changes through twelve tools. Plans require normal human review and
reuse live account and Key permissions. Global Services do not accept a manual
instance count. Advanced forms and other resource workflows remain pending.
The complete scoped lifecycle workflow remains unaccepted; review
the [current limitation](docs/ai-collaboration.md#workload-retirement-limitation)
before enabling these optional changes.
Inactive Registry removal requires a separate preview and human approval. Scoped
Bridge navigation reveals only authorized parent identity, not broader Project access.
See the [release note](docs/releases/server-1.6.594.md) and
[AI collaboration guide](docs/ai-collaboration.md) for activation,
supported operations, audit records and rollback.

## Quick start

These examples use a numeric version tag. Keep all three named volumes.

```sh
docker run -d --name pasturestack-server --restart unless-stopped -p 8080:8080 \
  -v pasturestack-cattle:/var/lib/cattle \
  -v pasturestack-mysql:/var/lib/mysql \
  -v pasturestack-mysqllog:/var/log/mysql \
  ghcr.io/pasturestack/server:v1.6.613
```

For HTTPS termination at a reverse proxy, set the exact public origin:

```yaml
services:
  pasturestack-server:
    image: ghcr.io/pasturestack/server:v1.6.613
    restart: unless-stopped
    ports:
      - "8080:8080"
    environment:
      PROXY_PLATFORM_PUBLIC_ORIGIN: https://stack.example.com
    volumes:
      - pasturestack-cattle:/var/lib/cattle
      - pasturestack-mysql:/var/lib/mysql
      - pasturestack-mysqllog:/var/log/mysql

volumes:
  pasturestack-cattle:
  pasturestack-mysql:
  pasturestack-mysqllog:
```

`PROXY_PLATFORM_PUBLIC_ORIGIN` accepts only `scheme://host[:port]`, without
credentials, path, query, or fragment. Configure HTTPS, authentication, backups,
and access policies before exposing the platform. Supported JVM and embedded
MariaDB environment variables are in [performance settings](docs/performance/README.md).

### First use

1. Open `http://<host>:8080`, or your configured HTTPS origin. Access control is
   initially disabled; keep the Server on a trusted network while completing setup.
2. In **Admin > Access Control > Local Authentication**, create the first
   administrator and choose **Enable Local Auth**. Sign out and back in to confirm
   that the account works.
3. In the **Default** environment, confirm the four system stacks:
   `network-services`, `ipsec`, `scheduler`, and `healthcheck`. With no Host yet,
   their services remain inactive while waiting for a Host.
4. Choose **Add Host** and the **Custom** option. On first use, confirm that the
   **Host Registration URL** is a Server address reachable from the node. Follow
   the [Host compatibility guide](docs/hosts/README.md), then copy and run the
   registration command generated by the UI on that Host.
5. Wait for the Host to become **Active**. The four system stacks should start
   their required networking, Metadata, DNS, scheduling, and health services
   automatically, without manually installing additional system stacks.
6. Before using the environment, check that a managed test workload can resolve
   internal service names and public DNS names, reach its required external
   endpoints, and report healthy through its configured health check.

The default Catalog source is included in the image at its pinned commit.
GitHub access is not required to identify or select those bundled template
revisions. Custom Catalogs and image pulls still require access to their own
sources. See [Catalog recovery](docs/upgrades/README.md#bundled-default-catalog)
for the integrity checks and the boundary for explicit source overrides.

## Upgrade and rollback

Back up the database and volumes, test a restore, then follow the
[upgrade guide](docs/upgrades/README.md). Preserve existing volume names,
environment variables, restart policy, AppArmor, and reverse-proxy configuration.
Do not replace existing volumes with new empty ones or run `docker compose down -v`.

Persisted image/download/catalog/Docker compatibility settings can outlive an
image upgrade; review their effective values. Explicit database settings override
new image `DEFAULT` values; for system-service images, check the global setting
`activeValue` as the effective version. Unknown custom values are not automatically
migrated. The migration tool is read-only by default and requires explicit
apply/rollback. Keep the previous image and
backup: after a database migration, rollback may require restoring matching data,
not merely selecting an older image tag.

After using API Key policy or expiry, do not downgrade directly to a
policy-unaware Engine: an older version can treat a restricted or expired Key
as full access. Follow the [API Key rollback safety guide](docs/upgrades/api-key-policy-rollback.md)
before any downgrade or database restore.

[GitHub Releases](https://github.com/PastureStack/server/releases) contain
versioned assets, SHA-256 checksums, and release records. Built-in templates come
from pinned [`catalog-templates`](https://github.com/PastureStack/catalog-templates)
source. Historical changes belong in [release notes](docs/releases).

## Development

Server consumes pinned source commits and verified component artifacts.
For local source/shell validation:

```sh
bash scripts/test
bash scripts/check-server-source-gates.sh
```

Runtime, database migration, registration, backup/restore, and upgrade validation
use isolated hosts. Publication is a separate, manually dispatched workflow.
See [ORIGIN.md](ORIGIN.md) and [SECURITY.md](SECURITY.md).

The component candidate build uses the same release Dockerfile and verification
gates. `server/build-component-candidate.sh` requires actual component commits
and SHA-256 values; it does not publish or deploy. Set
`PASTURESTACK_COMPONENT_ARTIFACT_DIR` to an isolated directory whose contents
exactly match the complete `component_assets` list in
[`server/build-api-explorer-patch-image.sh`](server/build-api-explorer-patch-image.sh).
Every asset is verified against its SHA-256 value. Without this directory, the
same hashes verify the versioned HTTPS release assets.

## Security evidence

Release SBOMs, raw findings and package-scoped dispositions describe different
boundaries. [Browser coverage and pending fixes](docs/security/browser-dependency-coverage.md)
records incomplete browser inputs and official distribution patch status.
A successful lookup or zero finding count does not establish full coverage.

## Language and licensing

The console packages thirteen locales, including Traditional Chinese for Taiwan.
Server bootstrap messages accept `PASTURESTACK_LOCALE=en-US` or `zh-TW`;
protocol fields and persisted identifiers are not translated.

The inherited project uses [Apache License 2.0](LICENSE), with attribution in
[COPYRIGHT_DETAILS.md](COPYRIGHT_DETAILS.md). Bundled components retain their own
licenses and notices.
