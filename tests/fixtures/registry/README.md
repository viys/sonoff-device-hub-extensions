# C1 synthetic fixtures

Only local tests use these snapshots. Device identities are invented and URLs under `registry-fixture.invalid` identify no downloadable artifacts. Digest inputs are inert test strings in `generate.py`. The fixture repository carries no blueprint YAML, device commands or production index.

- E01 pins the application schema and semantic validator in [application-pin.json](application-pin.json). The application is the canonical source.
- E02 adds revisions 1 and 2, a retained revoked release, two synthetic model rules and a negative inventory.
- E03 includes malformed JSON, duplicate keys and IDs, and an unresolved reference.
- E04 supplies valid-on-their-own replay and digest-mutation controls. The application cache tests evaluate their history-dependent outcomes and verify independent discovery.

Run `python tests/fixtures/registry/generate.py --check` for deterministic files. Run `python tests/fixtures/registry/verify.py --application ../sonoff-device-hub` in an environment with `jsonschema` 4.26.0, such as the pinned HA C1 image. The digest pin permits comparing local source bytes before the application commit is published. The app report records the end-to-end fixture results.
