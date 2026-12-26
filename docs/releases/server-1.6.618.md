# Server v1.6.618 candidate

The source pins Web Console 1.6.253. Server build, publication, deployment and
affected browser workflow acceptance remain pending. Do not install this
candidate; the current installation guide continues to identify v1.6.617.

## Verified component inputs

Web Console `1.6.253` is the immutable release built from producer commit
`10855b789dddfe74201376b77ec4feec38c77f1d`. Its archive SHA-256 is
`6b26313941a2e174403123a475f736d80884e22598f63df7b57001fc9bc9b432`;
the lock and runtime SBOM SHA-256 values are
`f61997f36a5b37562c19ddc5a0b817fe0983823a81c2b0b7a7d3a1380fa3d5c1`
and `5c908fb8f2fc1fa5e25c2fedba6613e54a4e1d7428d75b971f76a512c9c7a41a`.
The Engine remains `0.183.402`, Agent `1.2.37`, Catalog Service `0.20.20`
and managed LB `0.9.38`.

Service and host container charts use measured samples only. Idle readings
stay on the baseline. The table sizes its columns to the panel, including
the space taken by the service sidebar. Check the first reading, the next
reading and access to the actions menu in both desktop and narrow views.

Paged lists fit the panel and show the navigation controls. Verify that
the next page changes the records and that returning restores the first
page. Include audit logs and service logs in the layout check.

The browser now refreshes public settings after its native WebSocket
subscription reconnects. Setting changes invalidate the normalized LB image
candidate. The active tab must show the yellow upgrade action when a genuinely
newer managed image becomes available, without requiring a full page reload.
This does not upgrade an existing LB service by itself. Historical selection,
explicit rollback, custom images, digest pins and native service permissions
retain their existing boundaries.

The Ubuntu 26.04 runtime pins the official glibc `2.43-2ubuntu2.8`, Perl
`5.40.1-7ubuntu0.5` and shadow `1:4.17.4-2ubuntu3.1` security packages.
The package bytes have explicit SHA-256 pins and package metadata checks; the
native build and merged-rootfs scan must verify their installed versions.
The maintained vendor-pending ledger records only findings still lacking an
official Ubuntu 26.04 fix as reviewed on 2026-12-12. Raw findings and the
exact package set remain enforced by the release workflow; the ledger is not
an exclusion from the scan.

## Upgrade and rollback

Preserve the three named volumes, Compose environment overrides, restart and
security options, and the previous immutable Server image. Replace only the
Server image through the documented upgrade procedure. If affected browser
acceptance fails, restore the preceding Server image with the same volumes.
Do not reset the database or replace healthy managed services for this UI
refresh. QA acceptance is separate from the native image release checks;
production was not accessed for this change.
