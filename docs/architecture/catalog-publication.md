# Catalog and release engineering

2026-12-02 | Proposed companion to [application release research](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/research/release-engineering.md) and [ADR-007](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/decisions/architecture-decisions.md).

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

### Prepare a local candidate

Run `scripts/prepare_registry.py` with the application checkout that will consume the index. It uses the application's canonical v1 validator, verifies the exact locally staged bytes for every release URL, and writes the deterministic candidate only after every check passes.

```text
python scripts/prepare_registry.py --application ../sonoff-device-hub --manifests reviewed-metadata.json --assets staged-assets --output index.candidate.json
```

Supply the reviewed metadata in the existing wire shape, including the intended revision and UTC generation time. Arrange each staged YAML under its release tag, for example `staged-assets/extension/sonoff.remote-temperature/v1.0.0/blueprint.yaml`. For subsequent revisions, pass the exact current published snapshot with `--previous`. The command preserves published release identities and digests and requires a higher revision when the snapshot changes.

Current v1 accepts blueprints. This command prepares local bytes, while publication requires the assigned license or rights record and verification of the public release assets before replacing `registry/index.json`.

## CI trust boundaries

PR validation is read-only with no secrets, pinned reviewed actions, pinned schema and dependencies. No privileged workflow executes unreviewed community code. Separate build from publisher with minimal write scope; publisher verifies artifact and metadata, does not run untrusted scripts. Protect catalog paths through review/CODEOWNERS as feasible; same repository does not provide independent path-level GitHub write permissions. Verify tag protections and release limits before implementation. Signing/attestation and key rotation remain unresolved; hash alone not security certification.

## Catalog policy

Default proposed URL is raw.githubusercontent.com/viys/sonoff-device-hub-extensions/master/registry/index.json; path not yet published. No device instances, credentials or private network info in public catalog. Review publisher identity and license before acceptance. Explicit revocation blocks future installs and warns users; C2 requires successful online catalog revalidation before installation or update, even if browsing cache is fresh; never silently remove installed files. Never advertise unverified version compatibility. Only curated SONOFF sources are in scope; no custom-source workflow.

## Gate

Do not create production catalog, tags, releases or GitHub Actions in this documentation phase or B-market. C1 uses fixtures only; actual extension publication separately authorized. C1 uses local fixture generation first; release engineering remains a later authorized test. Test-only fixture publishing requires owner approval. No changes to app version needed for supported metadata/type updates. Exact signing mechanism, tag format, publication permissions, source field layout and retention policy require approval/validation.

## SONOFF product boundary (ADR-011)

SONOFF-only product. Curated extensions target supported SONOFF devices; other brands may participate as linked automation sources but are not independent supported products. Keep core modular and data-driven. Public extension intake, cross-brand marketplace, custom sources and general SDK are outside the product target; any change needs explicit owner decision.

## C1 handoff

B-market.2 accepted per [application report](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/poc/b-market.2-report.md); original evidence not independently rechecked. No implementation authorized by this update. Use [C1 fixture contract](https://github.com/viys/sonoff-device-hub-extensions/blob/master/docs/poc/c1-fixture-contract.md) and the pinned application [C1 contract](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/poc/c1-development-contract.md). Diagnostic logging/export belongs to the application; no sensitive fixture data, no production catalog or release.

## v0.8 governing design — 2026-12-03

[Application PLAN](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/PLAN.md), [product design](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/architecture/v0.8-product-design.md) and [revision contract](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/poc/v0.8-revision-contract.md) supersede conflicting historical requirements. Hub is management-only, device-first UI; Panel runs independently. One current PR per Quirk script, full approved Commit SHA revision instead of SemVer; content hash and ordered publication determine update, no manual duplicate source or update category. Blueprint/Panel retain SemVer. Existing C1–C4 code/fixtures preserved. See [extension revision contract](https://github.com/viys/sonoff-device-hub-extensions/blob/poc/p0-c2-c4/docs/poc/v0.8-extension-contract.md). Historical C1–C4 instructions are evidence, not renewed authorization. No business implementation or release authorized.
