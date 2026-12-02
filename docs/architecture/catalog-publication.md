# Catalog and release engineering

2026-12-02 | Proposed companion to [application release research](https://github.com/viys/sonoff-device-hub/blob/ecd4596d717afefae93e86a9d9c4880dd15f3a1c/docs/research/release-engineering.md) and [ADR-007](https://github.com/viys/sonoff-device-hub/blob/ecd4596d717afefae93e86a9d9c4880dd15f3a1c/docs/decisions/architecture-decisions.md).

## MVP boundary

MVP 1.0 is limited to maintained blueprints, ZHA quirks and device panels (first: ZBL Weekly Schedule), plus necessary device metadata/catalog and validation. Z2M converters, cards, packs, presets, tools and firmware remain long-term planning-only; general SDK, custom sources and public community intake are outside the product target; no scaffolding or implementation. Core remains modular and data-driven; canonical schema in application repository.

## Independent publication

Each extension has independent strict SemVer. Proposed tag extension/<stable-id>/vX.Y.Z and asset name including ID/version; validate GitHub tag/URL handling before adopting. Do not use repository-wide latest release. Artifacts referenced by original publisher, source commit, version, size and SHA-256. Same source/extension/version must not be republished with different bytes; retain observed/published release history to detect digest changes, including withdrawn versions.

```mermaid
flowchart TD
 S[Reviewed source metadata] --> V[Read-only validation and build]
 V --> A[Versioned artifact and digest]
 A --> P[Authorized publication]
 P --> F[Verify remote bytes and availability]
 F --> G[Generate complete catalog]
 G --> C[Validate and commit new revision]
 C --> H[Existing app refreshes]
```

Catalog-only changes follow validation and generation without triggering app release or unnecessary extension rebuild. Shared source changes validate all affected extensions. Generated index deterministic except publication revision/time. Keep revocations in same snapshot initially. Use monotonically increasing revision even to restore older content; no stale lower-revision rollback. Serialize publication, compare latest base before writing, retry generation against new base rather than overwrite concurrent changes. Failed artifact or index validation leaves previous catalog available.

## CI trust boundaries

PR validation is read-only with no secrets, pinned reviewed actions, pinned schema and dependencies. No privileged workflow executes unreviewed community code. Separate build from publisher with minimal write scope; publisher verifies artifact and metadata, does not run untrusted scripts. Protect catalog paths through review/CODEOWNERS as feasible; same repository does not provide independent path-level GitHub write permissions. Verify tag protections and release limits before implementation. Signing/attestation and key rotation remain unresolved; hash alone not security certification.

## Catalog policy

Default proposed URL is raw.githubusercontent.com/viys/sonoff-device-hub-extensions/master/registry/index.json; path not yet published. No device instances, credentials or private network info in public catalog. Review publisher identity and license before acceptance. Explicit revocation blocks future installs and warns users; C2 requires successful online catalog revalidation before installation or update, even if browsing cache is fresh; never silently remove installed files. Never advertise unverified version compatibility. Only curated SONOFF sources are in scope; no custom-source workflow.

## Gate

Do not create production catalog, tags, releases or GitHub Actions in this documentation phase or B-market. C1 uses fixtures only; actual extension publication separately authorized. C1 uses local fixture generation first; release engineering remains a later authorized test. Test-only fixture publishing requires owner approval. No changes to app version needed for supported metadata/type updates. Exact signing mechanism, tag format, publication permissions, source field layout and retention policy require approval/validation.

## SONOFF product boundary (ADR-011)

SONOFF-only product. Curated extensions target supported SONOFF devices; other brands may participate as linked automation sources but are not independent supported products. Keep core modular and data-driven. Public extension intake, cross-brand marketplace, custom sources and general SDK are outside the product target; any change needs explicit owner decision.

## C1 handoff

B-market.2 accepted per [application report](https://github.com/viys/sonoff-device-hub/blob/ecd4596d717afefae93e86a9d9c4880dd15f3a1c/docs/poc/b-market.2-report.md); original evidence not independently rechecked. No implementation authorized by this update. Use [C1 fixture contract](https://github.com/viys/sonoff-device-hub-extensions/blob/master/docs/poc/c1-fixture-contract.md) and the pinned application [C1 contract](https://github.com/viys/sonoff-device-hub/blob/ecd4596d717afefae93e86a9d9c4880dd15f3a1c/docs/poc/c1-development-contract.md). Diagnostic logging/export belongs to the application; no sensitive fixture data, no production catalog or release.
