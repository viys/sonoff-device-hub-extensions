# AGENTS.md — SONOFF Device Hub Extensions

## Repository

- Owns Blueprint files and device, Quirk, and Dashboard authoring data. Hub owns the integration, catalog client, and shared contract.
- Keep README current for layout, usage, and validation commands.

## Layout

```text
blueprints/automation/sonoff/*.yaml + tests/test_<stem>.py
quirks/catalog.yaml
dashboard/{local,upstream}.yaml + dashboard/local/<id>/*.js
devices/catalog.yaml
scripts/generate_catalog.py
```

Device `blueprints` / `quirks` / `dashboard` are paths. Hub expands `upstream|local/<card-id>`. Cards declare integrations; MQTT matches `model_id`, ZHA matches `model`.

## Dashboard cards

- Define third-party sources in `dashboard/upstream.yaml`. The generator records the current stable Release and matching asset, and Hub installs that selected asset.
- Define local modules in `dashboard/local.yaml`. The JS file carries `// sonoff_version: X.Y.Z` at the top. Local entries need no license or version field.
- Device refs: `upstream/<id>` or `local/<id>`. Optional `element` / `asset`. Rare blocklists: `blocked_tags` / `blocked_sha256`.
- Upstream contributors must publish a GitHub Release with the JS asset. Branch+commit distribution is not supported.

## Blueprints

Store curated automation YAML under `blueprints/automation/sonoff/`. Add the relative `.yaml` path to each applicable device's `blueprints` array. Keep one dedicated test per stem under `blueprints/tests/`.

## Quirks

- Record the repository, file, full commit, PR or branch, and SemVer in `quirks/catalog.yaml`.
- The generator verifies the upstream file and stages a versioned Pages artifact. Hub verifies its SHA-256 before installation. Change the version when changing the script bytes.

## Catalog

From Extensions root with PyYAML and jsonschema installed:

```sh
python scripts/generate_catalog.py --output build/catalog.json
python -B -m unittest discover -s scripts/tests
```

The Pages workflow assigns the official revision using the last published catalog. Local previews can reuse their revision.

## Changes

- Smallest fix; reuse before adding helpers; comment important steps. Preserve licenses and Quirk provenance.
- Explicit approval for releases, production catalog changes, destructive ops, or real-device writes.

## Tests and CI

- Name tests by behavior; Blueprint tests match YAML stems. Keep coverage when moving tests; update discovery/CI together.
- One check set for push/PR/manual. Use `gh workflow run` / `gh run watch --exit-status` / `gh pr checks --watch`; report verified results.
