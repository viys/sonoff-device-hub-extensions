# Extensions MVP 1.0 plan

2026-12-02 | Confirmed scope, not implementation authorization. Companion to [application PLAN](https://github.com/viys/sonoff-device-hub/blob/3e26ae8c7f16fcb12812447ea51350bec497f029/PLAN.md) and [ADR-010](https://github.com/viys/sonoff-device-hub/blob/3e26ae8c7f16fcb12812447ea51350bec497f029/docs/decisions/architecture-decisions.md). The application PLAN is authoritative.

MVP 1.0 is limited to maintained blueprints, ZHA quirks and device panels (first: ZBL Weekly Schedule), plus necessary device metadata/catalog and validation. Z2M converters, cards, packs, presets, tools, firmware, general SDK, custom sources and public community intake remain planning-only; no scaffolding or implementation. Core remains vendor-neutral; canonical schema in application repository.

B-local and B-market.1 owner accepted; BM04 blocked pending publication/brand approval, BM05–08 not run. This repository stays documentation-only until C1 separately authorized after B-market acceptance or explicit distribution-risk acceptance.

| Phase | Scope |
|---|---|
| C1 | Single-source blueprint-only schema fixtures, synthetic and later authorized read-only matching data |
| C2 | Synthetic then one authorized real remote-temperature blueprint; retain original links/provenance |
| C3 | One selected authorized real ZHA quirk; signature and firmware match, install/update/activation/recovery evidence |
| C4 | ZBL schedule editor source/protocol/rights review, independent panel artifact and narrow interface, real device read/write/read-back |
| MVP 1.0 | Three real features, independent compatible updates, security, distribution and regression acceptance |

No automatic phase advancement or public release. Executable code activation requires separate policy and trust review. If blocked, owner decides alternative; do not silently reduce MVP. No model-specific logic in core. See [implementation plan](docs/poc/implementation-plan.md) and [authoring](docs/architecture/extension-authoring.md).
