# Extensions architecture — revision 0.3

2026-12-02 | MVP scope confirmed; no implementation before C1 authorization. This repository contains maintained device extensions and the remote catalog, not the Home Assistant application.

Read the [application system design](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/architecture/system-design.md), [canonical protocol RFC](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/architecture/registry-protocol.md), [ADRs](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/decisions/README.md) and [PLAN](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/PLAN.md). The application repository is the only authority for wire schema. This repository consumes a pinned revision after approval.

- [MVP plan](../../PLAN.md): confirmed three-feature boundary.
- [Extension authoring](extension-authoring.md): boundaries, source metadata and validation.
- [Catalog publication](catalog-publication.md): independent release and trust controls.
- [Extension-side PoC](../poc/implementation-plan.md): synthetic fixtures and acceptance criteria.

See the [architecture review](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/architecture/review.md) for the shared gates and findings. No runtime directories, production catalog, workflows, SDK or extension code have been created. No official brand affiliation or Marketplace approval is implied.

## SONOFF product boundary (ADR-011)

SONOFF-only product. Curated extensions target supported SONOFF devices; other brands may participate as linked automation sources but are not independent supported products. Keep core modular and data-driven. Public extension intake, cross-brand marketplace, custom sources and general SDK are outside the product target; any change needs explicit owner decision.

## C1 handoff

B-market.2 accepted per [application report](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/poc/b-market.2-report.md); original evidence not independently rechecked. No implementation authorized by this update. Use [C1 fixture contract](https://github.com/viys/sonoff-device-hub-extensions/blob/master/docs/poc/c1-fixture-contract.md) and the pinned application [C1 contract](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/poc/c1-development-contract.md). Diagnostic logging/export belongs to the application; no sensitive fixture data, no production catalog or release.

## v0.8 governing design — 2026-12-03

[Application PLAN](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/PLAN.md), [product design](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/architecture/v0.8-product-design.md) and [revision contract](https://github.com/viys/sonoff-device-hub/blob/039b0c8516bb5ed5f77746021d94a40abafbc6af/docs/poc/v0.8-revision-contract.md) supersede conflicting historical requirements. Hub is management-only, device-first UI; Panel runs independently. One current PR per Quirk script, full approved Commit SHA revision instead of SemVer; content hash and ordered publication determine update, no manual duplicate source or update category. Blueprint/Panel retain SemVer. Existing C1–C4 code/fixtures preserved. See [extension revision contract](https://github.com/viys/sonoff-device-hub-extensions/blob/poc/p0-c2-c4/docs/poc/v0.8-extension-contract.md). Historical C1–C4 instructions are evidence, not renewed authorization. No business implementation or release authorized.
