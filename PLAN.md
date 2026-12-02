# Extensions MVP 1.0 plan

2026-12-02 | Confirmed scope, not implementation authorization. Companion to [application PLAN](https://github.com/viys/sonoff-device-hub/blob/1bfefe94888331e32fc718a58c37a2575f05148a/PLAN.md) and [ADR-010](https://github.com/viys/sonoff-device-hub/blob/1bfefe94888331e32fc718a58c37a2575f05148a/docs/decisions/architecture-decisions.md). The application PLAN is authoritative.

MVP 1.0 is limited to maintained blueprints, ZHA quirks and device panels (first: ZBL Weekly Schedule), plus necessary device metadata/catalog and validation. Z2M converters, cards, packs, presets, tools, firmware, general SDK, custom sources and public community intake are outside the product target; other listed types remain planning-only; no scaffolding or implementation. Core remains modular and data-driven; canonical schema in application repository.

B-local and B-market.1 owner accepted; BM04 blocked pending publication/brand approval, BM05–08 not run. This repository stays documentation-only until C1 separately authorized after B-market acceptance or explicit distribution-risk acceptance.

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
