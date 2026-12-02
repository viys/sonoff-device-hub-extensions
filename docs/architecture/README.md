# Extensions architecture — revision 0.3

2026-12-02 | MVP scope confirmed; no implementation before C1 authorization. This repository contains maintained device extensions and the remote catalog, not the Home Assistant application.

Read the [application system design](https://github.com/viys/sonoff-device-hub/blob/ecd4596d717afefae93e86a9d9c4880dd15f3a1c/docs/architecture/system-design.md), [canonical protocol RFC](https://github.com/viys/sonoff-device-hub/blob/ecd4596d717afefae93e86a9d9c4880dd15f3a1c/docs/architecture/registry-protocol.md), [ADRs](https://github.com/viys/sonoff-device-hub/blob/ecd4596d717afefae93e86a9d9c4880dd15f3a1c/docs/decisions/README.md) and [PLAN](https://github.com/viys/sonoff-device-hub/blob/ecd4596d717afefae93e86a9d9c4880dd15f3a1c/PLAN.md). The application repository is the only authority for wire schema. This repository consumes a pinned revision after approval.

- [MVP plan](../../PLAN.md): confirmed three-feature boundary.
- [Extension authoring](extension-authoring.md): boundaries, source metadata and validation.
- [Catalog publication](catalog-publication.md): independent release and trust controls.
- [Extension-side PoC](../poc/implementation-plan.md): synthetic fixtures and acceptance criteria.

See the [architecture review](https://github.com/viys/sonoff-device-hub/blob/ecd4596d717afefae93e86a9d9c4880dd15f3a1c/docs/architecture/review.md) for the shared gates and findings. No runtime directories, production catalog, workflows, SDK or extension code have been created. No official brand affiliation or Marketplace approval is implied.

## SONOFF product boundary (ADR-011)

SONOFF-only product. Curated extensions target supported SONOFF devices; other brands may participate as linked automation sources but are not independent supported products. Keep core modular and data-driven. Public extension intake, cross-brand marketplace, custom sources and general SDK are outside the product target; any change needs explicit owner decision.

## C1 handoff

B-market.2 accepted per [application report](https://github.com/viys/sonoff-device-hub/blob/ecd4596d717afefae93e86a9d9c4880dd15f3a1c/docs/poc/b-market.2-report.md); original evidence not independently rechecked. No implementation authorized by this update. Use [C1 fixture contract](https://github.com/viys/sonoff-device-hub-extensions/blob/master/docs/poc/c1-fixture-contract.md) and the pinned application [C1 contract](https://github.com/viys/sonoff-device-hub/blob/ecd4596d717afefae93e86a9d9c4880dd15f3a1c/docs/poc/c1-development-contract.md). Diagnostic logging/export belongs to the application; no sensitive fixture data, no production catalog or release.
