# Server v1.6.619 candidate

This is a source candidate. Release checks, artifact signing and publication
are pending. Keep using the published installation instructions until a
signed image is available. The local build digest is not a registry digest.

## Verified component inputs

Server packages Web Console 1.6.255, Orchestration Engine v0.183.402,
Catalog Service v0.20.21 and Compose CLI v0.14.48. The bootstrap image
remains v1.2.37. On Linux, verify Host API v0.38.13 before updating the
Node Agent package to v0.13.41. The bootstrap tag alone cannot identify
the installed packages.

| Web Console input | Pinned value |
|---|---|
| Source commit | `0351220e7194aba0a5dfade5eea573e890d0a5e3` |
| Archive SHA-256 | `c49c3a8dcb5eda83d14f5aabc2d2ee2f97f0c24c885f08ff2b7c005e022c7cb0` |
| Package lock SHA-256 | `6eb03b09dada719fe50c14d5eac78d244877b2cda83b3c167e93caa16323e976` |
| Runtime SBOM SHA-256 | `51318596e78018df4082cc7162e6c88b38f21845ec1b52de2879d69d610ccf62` |

The packaged agent and driver archives are readable by the unprivileged
Server process on a fresh installation. They remain owned by root.

## Managed load balancers

The managed image is v0.9.38 with HAProxy 3.5.0. Replacing Server preserves
existing service images. To update an older managed image, use the yellow
image update link in the stack or service details. Confirm both versions.
Custom images and digest pins require an explicit operator decision.

An unchanged same-environment selector may carry an explicit weight of 1.
An image-only upgrade keeps that selector and the previous launch settings.
Changing a routing rule still requires normal validation.

Check the running HAProxy version, replacement health, traffic at both
backends and any session affinity rules before choosing **Finish upgrade**.
Use **Roll back** while the previous configuration is available if a check
fails. A single replica with stop-first replacement can interrupt traffic.

## Container metrics and layout

CPU, memory, network and storage charts wait for real measurements. A dot
marks the first sample, including a zero reading. Subsequent samples form
a trend. Resizing the panel preserves the history and aligns the header
with the columns. User-selected column widths can still require scrolling.

## Upgrade and recovery

Preserve all three named volumes and the existing deployment settings.
Verify the embedded UI, host connections and service traffic after startup
and again after restart. For a platform rollback, use the prior verified
Server image and the matching data backup when required. Rolling back a
load balancer is a separate service operation.
