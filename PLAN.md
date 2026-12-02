# Extensions MVP 1.0 plan

2026-12-02 | Confirmed scope, not implementation authorization. Companion to [application PLAN](https://github.com/viys/sonoff-device-hub/blob/ecd4596d717afefae93e86a9d9c4880dd15f3a1c/PLAN.md) and [ADR-010](https://github.com/viys/sonoff-device-hub/blob/ecd4596d717afefae93e86a9d9c4880dd15f3a1c/docs/decisions/architecture-decisions.md). The application PLAN is authoritative.

MVP 1.0 is limited to maintained blueprints, ZHA quirks and device panels (first: ZBL Weekly Schedule), plus necessary device metadata/catalog and validation. Z2M converters, cards, packs, presets, tools and firmware remain long-term planning-only; general SDK, custom sources and public community intake are outside the product target; no scaffolding or implementation. Core remains modular and data-driven; canonical schema in application repository.

B-local and B-market.1/.2 owner accepted; BM04–08 reported PASS, scheduled version discovery NOT RUN. This repository stays documentation-only until C1 separately authorized.

| Phase | Scope |
|---|---|
| C1 | Single-source blueprint-only schema fixtures, synthetic and later authorized read-only matching data |
| C2 | Synthetic then one authorized real remote-temperature blueprint; retain original links/provenance |
| C3 | One selected authorized real ZHA quirk; signature and firmware match, install/update/activation/recovery evidence |
| C4 | ZBL schedule editor source/protocol/rights review, independent panel artifact and narrow interface, real device read/write/read-back |
| MVP 1.0 | Three real features, independent compatible updates, security, distribution and regression acceptance |

No automatic phase advancement or public release. Executable code activation requires separate policy and trust review. If blocked, owner decides alternative; do not silently reduce MVP. No model-specific logic in core. See [implementation plan](docs/poc/implementation-plan.md) and [authoring](docs/architecture/extension-authoring.md).

## SONOFF product boundary (ADR-011)

SONOFF-only product. Curated extensions target supported SONOFF devices; other brands may participate as linked automation sources but are not independent supported products. Keep core modular and data-driven. Public extension intake, cross-brand marketplace, custom sources and general SDK are outside the product target; any change needs explicit owner decision.

## C1 handoff

B-market.2 accepted per [application report](https://github.com/viys/sonoff-device-hub/blob/ecd4596d717afefae93e86a9d9c4880dd15f3a1c/docs/poc/b-market.2-report.md); original evidence not independently rechecked. No implementation authorized by this update. Use [C1 fixture contract](https://github.com/viys/sonoff-device-hub-extensions/blob/master/docs/poc/c1-fixture-contract.md) and the pinned application [C1 contract](https://github.com/viys/sonoff-device-hub/blob/ecd4596d717afefae93e86a9d9c4880dd15f3a1c/docs/poc/c1-development-contract.md). Diagnostic logging/export belongs to the application; no sensitive fixture data, no production catalog or release.
