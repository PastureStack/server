# Server v1.6.614 candidate

Prepared source only; no Server 614 image or release has been published.
QA browser lifecycle acceptance remains pending.

## Verified component inputs

Package Web Console 1.6.249 and the immutable Engine 0.183.400 artifact. Engine
399 repaired the typed core and frozen v1 schemas, but the user authorization
overlay still removed secondaryLaunchConfigs from the v2-beta API used by the UI.
This update restores reads of that one persisted field without granting writes,
resource methods, actions or access to other service kinds.

Keep managed LB v0.9.38 (HAProxy 3.5.0, AWS-LC 5.15.0, Lua 5.4.8), its independent
creation default and update recommendation, and ordinary downgrade rejection.
Existing service upgrade, previous primary/secondary, rollback and finish remain
native transactions. No runtime patch, database rewrite or Catalog identity change.

The actual canonical v2 project read must preserve the nonempty sidekick before
any UI writes. Qualification then requires two independent browser transactions:
upgrade/rollback and upgrade/finish, actual binary/HTTP/TCP, mounted data, nullable
and whitespace configuration, refresh and a separately recorded Server restart.
The target matrix and parser negative controls are bound to this release; unit
tests or v1 API evidence alone cannot claim this browser lifecycle has passed.

Retain the official rsync 3.5.2+ds1-2ubuntu0.26.04.1 fix, 26 vendor-unfixed
LOW/MEDIUM advisories (62 exact package rows) and the incomplete browser scan
coverage disclosure. AWS/KVM remain outside this acceptance scope. Preserve the
previous image, configuration and matching database/volume backup for rollback;
keep all named volumes and deployment protections. QA only; no production access.

The recent Ubuntu snapshot endpoint returns transport errors. The existing build
download owner may recover only the reviewed 28-package set from official APT
mirrors, with native signatures plus the original exact version, architecture,
size and SHA256 records. Signature/index-hash errors cannot activate recovery;
unreviewed or changed bytes remain rejected. Older snapshot callers keep their
original fail-closed behavior. The rsync test harness uses signed official
mirrors, exports only the fixed original .deb and does not export its dependencies.
