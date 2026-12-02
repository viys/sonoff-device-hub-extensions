# Extensions architecture — revision 0.3

2026-12-02 | MVP scope confirmed; no implementation before C1 authorization. This repository contains maintained device extensions and the remote catalog, not the Home Assistant application.

Read the [application system design](https://github.com/viys/sonoff-device-hub/blob/3e26ae8c7f16fcb12812447ea51350bec497f029/docs/architecture/system-design.md), [canonical protocol RFC](https://github.com/viys/sonoff-device-hub/blob/3e26ae8c7f16fcb12812447ea51350bec497f029/docs/architecture/registry-protocol.md), [ADRs](https://github.com/viys/sonoff-device-hub/blob/3e26ae8c7f16fcb12812447ea51350bec497f029/docs/decisions/README.md) and [PLAN](https://github.com/viys/sonoff-device-hub/blob/3e26ae8c7f16fcb12812447ea51350bec497f029/PLAN.md). The application repository is the only authority for wire schema. This repository consumes a pinned revision after approval.

- [MVP plan](../../PLAN.md): confirmed three-feature boundary.
- [Extension authoring](extension-authoring.md): boundaries, source metadata and validation.
- [Catalog publication](catalog-publication.md): independent release and trust controls.
- [Extension-side PoC](../poc/implementation-plan.md): synthetic fixtures and acceptance criteria.

See the [architecture review](https://github.com/viys/sonoff-device-hub/blob/3e26ae8c7f16fcb12812447ea51350bec497f029/docs/architecture/review.md) for the shared gates and findings. No runtime directories, production catalog, workflows, SDK or extension code have been created. No official brand affiliation or Marketplace approval is implied.
