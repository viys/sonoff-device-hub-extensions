# Extensions architecture — revision 0.2

2026-12-02 | Reviewed engineering proposal; no extension work during P0-B. This repository contains maintained device extensions and the remote catalog, not the Home Assistant application.

Read the [application system design](https://github.com/viys/sonoff-device-hub/blob/master/docs/architecture/system-design.md), [canonical protocol RFC](https://github.com/viys/sonoff-device-hub/blob/master/docs/architecture/registry-protocol.md), [ADRs](https://github.com/viys/sonoff-device-hub/blob/master/docs/decisions/README.md) and [PLAN](https://github.com/viys/sonoff-device-hub/blob/master/PLAN.md). The application repository is the only authority for wire schema. This repository consumes a pinned revision after approval.

- [Extension authoring](extension-authoring.md): boundaries, source metadata and validation.
- [Catalog publication](catalog-publication.md): independent release and trust controls.
- [Extension-side PoC](../poc/implementation-plan.md): synthetic fixtures and acceptance criteria.

See the [architecture review](https://github.com/viys/sonoff-device-hub/blob/master/docs/architecture/review.md) for the shared gates and findings. No runtime directories, production catalog, workflows, SDK or extension code have been created. No official brand affiliation or Marketplace approval is implied.
