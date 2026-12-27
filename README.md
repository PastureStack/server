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

[Server v1.6.617](https://github.com/PastureStack/server/releases/tag/v1.6.617)
packages Engine `v0.183.402`, Web Console `1.6.250`, Agent `v1.2.37`,
Compose `0.14.47`, Host API `0.38.12` and optional Bridge `0.2.37`.
Managed LB `v0.9.38` contains HAProxy `3.5.0`, AWS-LC `5.15.0` and Lua `5.4.8`.
Existing services require native upgrade transactions; replacing Server alone
does not update their saved images.

Ordinary managed LB updates require a newer image. Historical selection,
explicit rollback, custom images and digest pins retain their boundaries.
Canonical v2 reads preserve sidekicks. Primary listener ownership, native repair
of historical duplicate ports and correct handling of removed records keep
rollback from re-reserving stale ports. Catalog Service `v0.20.20` retains
verified bundled recovery, historical revisions and explicit overrides.
See the [release evidence and limits](docs/releases/server-1.6.617.md),
[upgrade guide](docs/upgrades/README.md) and [compatibility contract](COMPATIBILITY.md).

Browser builds use official Glob/Terser security updates and verified Minimatch
source fixes. Runtime SBOMs retain actual Sass, Webpack and embedded-source
ownership. Advisory-index limitations and original findings remain explicit in
the release evidence.

## Source build for v1.6.619

This checkout targets Web Console 1.6.255, Node Agent 0.13.41 and Host API
0.38.13. Release checks are pending. The installation commands below use
the published Server. See the [candidate notes](docs/releases/server-1.6.619.md)
for package identities and upgrade checks.

On Linux, install the matching Host API before updating the Node Agent.
Preserve the host ID and all three named volumes. The bootstrap image
and Node Agent package have separate versions.

### Upgrade a managed load balancer

Open the yellow image update link in the stack or service details.
Confirm that the target is newer. Check the running HAProxy version,
traffic at both backends and session affinity before choosing **Finish upgrade**. If a check fails, choose **Roll back** while the previous
configuration is available. A single replica using stop-first can
interrupt traffic during replacement.

### Check container metrics

Open the service's Containers tab. CPU, memory, network and storage should
show the first real sample as a point and a trend from the second sample.
Verify that IP, host and action columns remain reachable after resizing.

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
  ghcr.io/pasturestack/server:v1.6.617
```

For HTTPS termination at a reverse proxy, set the exact public origin:

```yaml
services:
  pasturestack-server:
    image: ghcr.io/pasturestack/server:v1.6.617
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

### Verify the embedded console after a Server update

Check the Server version and the Web Console files served by that instance.
An independently published console is not automatically installed with an
older Server. After reloading the page, check CPU, memory, network and storage
as the first samples arrive. Open a paged list in a wide and a narrow panel.
Make sure automatic columns follow the available width, page changes show the
correct rows and a manually adjusted column keeps its size.

### Verify service upgrades in the UI

Updating Server does not replace existing load balancers or system stacks.
Reload an older tab once to load the new console. In **Stacks**, look for the
yellow image upgrade on the managed load balancer row and in its details.
Check the service name and both tags against the effective recommendation
(`lb.instance.image.upgrade`). An image pinned by digest, a custom repository,
or a missing upgrade action needs separate review. For Catalog stacks, check
the installed revision and the chosen target revision before submitting.

In QA, use one transaction to test rollback and another to finish the upgrade.
Verify that the newer image is never offered a downgrade.
Check the running image, embedded binary, traffic and retained configuration
after each transition. Reopen the page to confirm the candidate is gone.
Test every affected service type before recommending the update to operators.

## Development

For a low-disk preflight, run `python scripts/verify-release-inputs.py` with
Python 3.10+ and an authenticated GitHub CLI. It checks the sizes and SHA-256
of published component bytes against the Dockerfile without extracting them.
The image build, required checks and browser acceptance remain separate.

If hosted runs are unavailable, use a clean Linux checkout, Python 3.14.9
and Docker to run the component checks locally. Keep the evidence outside
the checkout. Use the reviewed commit ID for the candidate.

```sh
python3 -B scripts/verify-current-inputs-local.py --commit "$(git rev-parse HEAD)" --out ../component-evidence
```

For separate machines, use `--scope source` or `--scope artifacts` with
distinct output directories. Verify both receipts against the same commit
and tree. Each scope records failures independently. A partial run never
marks the full job complete. Local checks do not publish an image or
report results on behalf of a required GitHub App.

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
