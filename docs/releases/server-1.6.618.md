# Server v1.6.618 candidate

The source pins Web Console 1.6.252. Server build, publication, deployment and
affected browser workflow acceptance remain pending. Do not install this
candidate; the current installation guide continues to identify v1.6.617.

## Verified component inputs

Web Console `1.6.252` is the immutable release built from producer commit
`42892b7b0a2401089bf45a2118e63588e826c9ee`. Its archive SHA-256 is
`34031ff3273fd049e60bdb75676194255b210b848729ba305b250a4f57fa7780`;
the lock and runtime SBOM SHA-256 values are
`329af3900f1744e1682508eafc3633d95b3d04e85850b4decd7adb682b0ec7fd`
and `74d5ad84cbcae90df40008a42e65125f6d1f2f2f626736527c4cd6e0f1d6695b`.
The Engine remains `0.183.402`, Agent `1.2.37`, Catalog Service `0.20.20`
and managed LB `0.9.38`.

Service and host container charts use measured samples only. Idle readings
stay on the baseline. The table sizes its columns to the panel, including
the space taken by the service sidebar. Check the first reading, the next
reading and access to the actions menu in both desktop and narrow views.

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
