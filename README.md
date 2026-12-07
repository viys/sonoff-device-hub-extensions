# SONOFF Device Hub Extensions

Maintained SONOFF device extensions and the curated registry for SONOFF Device Hub.

This is the monorepo for maintained SONOFF device extensions and the curated registry consumed by [SONOFF Device Hub](https://github.com/viys/sonoff-device-hub). The application is distributed separately.

## Repository layout

```text
blueprints/                        # Blueprint sources (flat SONOFF automation path)
  automation/sonoff/*.yaml         # One YAML per curated blueprint
  tests/test_<stem>.py             # One-to-one dedicated test per stem
  extensions.toml                  # Stem -> extension_id / version / device mapping
quirks/                            # ZHA quirk pointer metadata (no local .py source)
  sonoff/<quirk-id>/SOURCE.json    # Upstream PR, commit, path, digest
panels/                            # Independent panel components (future)
devices/                           # Device matching metadata (one JSON per model)
registry/                          # Generated-only output — do NOT hand-edit
  index.json                       # Produced by scripts/prepare_registry.py
scripts/                           # Catalog generation and validation tools
tests/                             # Repository-wide fixtures and integration tests
docs/                              # Developer and user documentation
```

> **`registry/index.json` is generated output.** Assemble with `scripts/generate_manifests.py`, then validate via `scripts/prepare_registry.py` / Hub schema. Manual edits will be overwritten.
>
> **Distribution:** Catalog stores blueprint `source_path` + `sha256` (no absolute download URLs, no GitHub Releases). Hub resolves downloads from its configured **extensions repository + git ref** (default `viys/sonoff-device-hub-extensions` @ `master`). Change Hub options to test another branch or fork without editing the catalog.
>
> **Quirk updates:** CI monitors upstream PR digests and may open review candidates. **Never publish quirk changes without explicit maintainer approval.** See [extension authoring](docs/architecture/extension-authoring.md).

## Distribution

Extensions will have independent versions and release artifacts. The application will refresh the remote catalog at runtime, so new compatible extensions and catalog updates do not require an application release. Catalog publication must follow artifact availability and validation.

## Contributions

Contributions for SONOFF devices may be reviewed by maintainers; preserve source ownership and licensing. No public extension marketplace or custom repository intake is planned.

## Development

Read the [project plan](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/PLAN.md) and [AGENTS.md](AGENTS.md) before contributing. See [architecture](docs/architecture/README.md) and [extension-side PoC](docs/poc/implementation-plan.md). This repository remains documentation-only until the owner approves C1. See [PLAN](PLAN.md). Existing blueprints will be selectively migrated after compatibility and licensing checks, not used as a runtime dependency.

## License and affiliation

See [LICENSE](LICENSE). Third-party artifacts retain their respective licenses. Brand usage and official affiliation remain subject to confirmation.

## SONOFF product boundary (ADR-011)

SONOFF-only product. Curated extensions target supported SONOFF devices; other brands may participate as linked automation sources but are not independent supported products. Keep core modular and data-driven. Public extension intake, cross-brand marketplace, custom sources and general SDK are outside the product target; any change needs explicit owner decision.

## C1 handoff

B-market.2 accepted per [application report](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/poc/b-market.2-report.md); original evidence not independently rechecked. No implementation authorized by this update. Use [C1 fixture contract](https://github.com/viys/sonoff-device-hub-extensions/blob/master/docs/poc/c1-fixture-contract.md) and the pinned application [C1 contract](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/poc/c1-development-contract.md). Diagnostic logging/export belongs to the application; no sensitive fixture data, no production catalog or release.

## v0.8 governing design — 2026-12-03

[Application PLAN](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/PLAN.md), [product design](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/architecture/v0.8-product-design.md) and [revision contract](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/poc/v0.8-revision-contract.md) supersede conflicting historical requirements. Hub is management-only, device-first UI; Panel runs independently. One current PR per Quirk script, full approved Commit SHA revision instead of SemVer; content hash and ordered publication determine update, no manual duplicate source or update category. Blueprint/Panel retain SemVer. Existing C1–C4 code/fixtures preserved. See [extension revision contract](https://github.com/viys/sonoff-device-hub-extensions/blob/poc/p0-c2-c4/docs/poc/v0.8-extension-contract.md). Historical C1–C4 instructions are evidence, not renewed authorization. No business implementation or release authorized.
