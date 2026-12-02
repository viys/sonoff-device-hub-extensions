# Extensions-side PoC plan

2026-12-02 | Proposed; no code or tests executed. Follow [application PoC](https://github.com/viys/sonoff-device-hub/blob/master/docs/poc/implementation-plan.md). P0-B requires no changes to extension content. Wait for owner approval and B gate before C1.

| Work ID | Companion app task | Deliverable / acceptance |
|---|---|---|
| E01 | C01 | Pin approved canonical schema commit; fixture metadata validates in both repositories; synthetic namespace and devices clearly test-only |
| E02 | C02/C03 | Two catalog fixtures, compatible and unknown device rules, malformed/duplicate/old/revoked variants; app handles correctly |
| E03 | C04 | Two independent synthetic blueprint versions and hashes; unchanged app discovers update; no repo-wide latest selection |
| E04 | C05 | Validate deterministic generation and source isolation; failure leaves previous valid fixture |
| E05 | C06–C10 | Only after C1 and blueprint gate: inert automation blueprint with stable identity, compatible update and deliberately invalid test variant; verify install, backup, rollback, reference protection |
| E06 | future release test | Simulate concurrent publication, failed build and unavailable artifact; no catalog pointer to missing asset |

Use local fixture/mocked transport first. Remote fixture publication only after explicit approval, separate test channel/path, no production catalog. No real SONOFF hardware/firmware data, existing blueprint migration, executable quirk/converter/panel or community intake. Do not run automation automatically. Preserve fixture provenance and actual pass/fail evidence; record versions, checks and unrun tests. Any invalid publication, unexpected device write or user-file loss blocks progression.

No tags, workflows, manifests or runtime directories created in this phase.
