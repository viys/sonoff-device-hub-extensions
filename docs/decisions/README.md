# Extension-side architecture decisions

2026-12-02 | Companion to [canonical ADR register](https://github.com/viys/sonoff-device-hub/blob/ecd4596d717afefae93e86a9d9c4880dd15f3a1c/docs/decisions/README.md). Do not create independent conflicting ADRs.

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
| ADR-010 | Only Blueprint, ZHA Quirk and ZBL-first Device Panel in MVP | Confirmed product scope |

Schema is owned by application repository. See [authoring](../architecture/extension-authoring.md) and [publication](../architecture/catalog-publication.md). Document review completed; proposals remain unvalidated and require phase approval. B-local and B-market.1/.2 accepted; C1 awaiting authorization. C1 and each later phase require explicit approval. No extension work authorized. no code or release created.

## SONOFF product boundary (ADR-011)

SONOFF-only product. Curated extensions target supported SONOFF devices; other brands may participate as linked automation sources but are not independent supported products. Keep core modular and data-driven. Public extension intake, cross-brand marketplace, custom sources and general SDK are outside the product target; any change needs explicit owner decision.

## C1 handoff

B-market.2 accepted per [application report](https://github.com/viys/sonoff-device-hub/blob/ecd4596d717afefae93e86a9d9c4880dd15f3a1c/docs/poc/b-market.2-report.md); original evidence not independently rechecked. No implementation authorized by this update. Use [C1 fixture contract](https://github.com/viys/sonoff-device-hub-extensions/blob/master/docs/poc/c1-fixture-contract.md) and the pinned application [C1 contract](https://github.com/viys/sonoff-device-hub/blob/ecd4596d717afefae93e86a9d9c4880dd15f3a1c/docs/poc/c1-development-contract.md). Diagnostic logging/export belongs to the application; no sensitive fixture data, no production catalog or release.
