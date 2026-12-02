# Extension-side architecture decisions

2026-12-02 | Companion to [canonical ADR register](https://github.com/viys/sonoff-device-hub/blob/3e26ae8c7f16fcb12812447ea51350bec497f029/docs/decisions/README.md). Do not create independent conflicting ADRs.

| Reference | Extension repository implication | Status |
|---|---|---|
| ADR-001 | Registry and maintained content coexist in this repository; community code stays with authors | Confirmed |
| ADR-004 | Generate one complete versioned catalog from reviewed source metadata | Proposed |
| ADR-005 | Device rules declarative; no executable matching | Proposed |
| ADR-006 | Manifests describe artifacts, not commands or target paths | Proposed |
| ADR-007 | Independent extension releases; artifact before catalog; isolated CI | Proposed |
| ADR-008 | Synthetic fixture first, no production publication without approval | Proposed |
| ADR-009 | Executable extension activation gated by policy and testing | Deferred |
| ADR-010 | Only Blueprint, ZHA Quirk and ZBL-first Device Panel in MVP | Confirmed product scope |

Schema is owned by application repository. See [authoring](../architecture/extension-authoring.md) and [publication](../architecture/catalog-publication.md). Document review completed; proposals remain unvalidated and require phase approval. B-local and B-market.1 accepted; B-market.2 not authorized. C1 and each later phase require explicit approval. No extension work authorized. no code or release created.
