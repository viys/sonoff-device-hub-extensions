# Extension-side architecture decisions

2026-12-02 | Companion to [canonical ADR register](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/decisions/README.md). Do not create independent conflicting ADRs.

| Reference | Extension repository implication | Status |
|---|---|---|
| ADR-001 | Registry and maintained content coexist in this repository; external SONOFF contributions preserve authorship | Confirmed |
| ADR-004 | Generate one complete versioned catalog from reviewed source metadata | Proposed |
| ADR-005 | Device rules declarative; no executable matching | Proposed |
| ADR-006 | Manifests describe artifacts, not commands or target paths | Proposed |
| ADR-007 | Independent extension releases; artifact before catalog; isolated CI | Proposed |
| ADR-008 | Synthetic fixture first, no production publication without approval | Proposed |
| ADR-009 | Executable extension activation gated by policy and testing | Deferred |
| ADR-011 | SONOFF-only product; no cross-brand marketplace | Confirmed |
| ADR-012 | Sanitized diagnostics; app owns logging/export, fixtures supply test cases | Confirmed requirement; implementation pending |
| ADR-013 | Device-first UI; independent Panels | Confirmed design, implementation pending |
| ADR-014 | One current PR per Quirk, commit-based revision | Confirmed design, implementation pending |
| ADR-010 | Only Blueprint, ZHA Quirk and ZBL-first Device Panel in MVP | Confirmed product scope |

Schema is owned by application repository. See [authoring](../architecture/extension-authoring.md) and [publication](../architecture/catalog-publication.md). Document review completed; proposals remain unvalidated and require phase approval. B-local and B-market.1/.2 accepted; R1–R6 awaiting authorization. C1 and each later phase require explicit approval. No extension work authorized. no code or release created.

## SONOFF product boundary (ADR-011)

SONOFF-only product. Curated extensions target supported SONOFF devices; other brands may participate as linked automation sources but are not independent supported products. Keep core modular and data-driven. Public extension intake, cross-brand marketplace, custom sources and general SDK are outside the product target; any change needs explicit owner decision.

## C1 handoff

B-market.2 accepted per [application report](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/poc/b-market.2-report.md); original evidence not independently rechecked. No implementation authorized by this update. Use [C1 fixture contract](https://github.com/viys/sonoff-device-hub-extensions/blob/master/docs/poc/c1-fixture-contract.md) and the pinned application [C1 contract](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/poc/c1-development-contract.md). Diagnostic logging/export belongs to the application; no sensitive fixture data, no production catalog or release.

## v0.8 governing design — 2026-12-03

[Application PLAN](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/PLAN.md), [product design](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/architecture/v0.8-product-design.md) and [revision contract](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/poc/v0.8-revision-contract.md) supersede conflicting historical requirements. Hub is management-only, device-first UI; Panel runs independently. One current PR per Quirk script, full approved Commit SHA revision instead of SemVer; content hash and ordered publication determine update, no manual duplicate source or update category. Blueprint/Panel retain SemVer. Existing C1–C4 code/fixtures preserved. See [extension revision contract](https://github.com/viys/sonoff-device-hub-extensions/blob/poc/p0-c2-c4/docs/poc/v0.8-extension-contract.md). Historical C1–C4 instructions are evidence, not renewed authorization. No business implementation or release authorized.
