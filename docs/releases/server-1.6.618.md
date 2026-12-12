# Server v1.6.618 candidate

The source pins Web Console 1.6.251. Server build, publication, deployment and
affected browser workflow acceptance remain pending. Do not install this
candidate; the current installation guide continues to identify v1.6.617.

## Verified component inputs

Web Console `1.6.251` is the immutable release built from producer commit
`69b54dc8c4957766adabc08c764854b245ae651d`. Its archive SHA-256 is
`9dcfe823781fd2a093c7c86751538b8bd0e720c35e88c8a8320f82d9e67c0e9d`;
the lock and runtime SBOM SHA-256 values are
`8dfc52b849b4b0902d5ae383f7ac60518c0bdb37ded511c31f47eedc5f1bcac7`
and `a4ecf6f2ad2365854009dc59b057266cdbcbe7af7dc4f946f6b6ea2f22d28fd3`.
The Engine remains `0.183.402`, Agent `1.2.37`, Catalog Service `0.20.20`
and managed LB `0.9.38`.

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
