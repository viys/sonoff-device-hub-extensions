# AGENTS.md — SONOFF Device Hub Extensions

## Repository

- Owns Blueprint files and device, Quirk, and Dashboard authoring data. Hub owns the integration, catalog client, and shared contract.
- Manage this repository as a monorepo. Blueprints, Quirks, Dashboard cards, device records, and the catalog generator stay in this one repository. A change that crosses those areas is one change: update the authoring files and the generator together, and do not split them into separate repositories.
- Neither this repository nor Hub has been moved or officially released. Version 1.0.0 and later counts as released. Until then, do not keep compatibility with earlier catalog protocols, authoring layouts, or unpublished Pages snapshots, including drafts of this protocol. The generated catalog uses `schema_version` 1, published at `/catalog.json`.
- Default development branch is `dev`. Production Pages content for `/catalog.json` comes only from `master`. Preview Pages content for `/preview/catalog.json` comes from `dev`.
- Keep README current for layout, usage, and validation commands.

## Layout

```text
blueprints/automation/sonoff/*.yaml + tests/test_<stem>.py
quirks/catalog.yaml
dashboard/catalog.yaml + dashboard/sonoff/<id>.js + tests/*.test.mjs
devices/catalog.yaml
tools/catalog/generate_catalog.py
tools/blueprints/
tools/dashboard/run_coverage.mjs
config/testing/
```

Device `blueprints`, `quirks`, and `dashboard` list stable ids. Cards declare integrations; MQTT matches `model_id`, ZHA matches `model`.

## Dashboard cards

- Define third-party sources under `upstream` in `dashboard/catalog.yaml`. The generator records the current stable Release asset selected for Hub.
- Define first-party modules under `sonoff` in `dashboard/catalog.yaml`. The JS file carries `// sonoff_version: X.Y.Z` on its first line. These entries need no license or version field.
- Devices list card ids. Optional `element` / `asset`. Rare blocklists: `blocked_tags` / `blocked_sha256`.
- Upstream contributors must publish a GitHub Release with the JS asset. Branch+commit distribution is not supported.
- Protocol helpers in first-party modules are covered by Node tests under `dashboard/tests/`.

## Blueprints

Store curated automation YAML under `blueprints/automation/sonoff/`. Add each blueprint id to the applicable device's `blueprints` array. Keep one dedicated test per stem under `blueprints/tests/`.

## Quirks

- Record the repository, file, full commit, PR or branch, and SemVer in `quirks/catalog.yaml`.
- Local generation copies `version` and the pinned download URL into the catalog and does not contact GitHub. The Pages workflow checks the upstream file and stages `quirks/<id>/<version>/quirk.py`. Replacing the file at an existing version path is allowed.

## Catalog

From Extensions root with test dependencies installed:

```sh
python -m pip install -r config/testing/requirements.txt
python tools/catalog/generate_catalog.py --repository OWNER/REPO --ref master --output build/catalog.json
python -B -m unittest discover -s tools/catalog/tests
```

Local generation writes the catalog from the working tree and does not contact GitHub. The Pages workflow assembles production from `master` and preview from `dev` into one site:

- Official Hub source: `https://viys.github.io/sonoff-device-hub-extensions/catalog.json`
- Preview paste URL: `https://viys.github.io/sonoff-device-hub-extensions/preview/catalog.json`

## Changes

- Smallest fix; reuse before adding helpers; comment important steps. Preserve licenses and Quirk provenance.
- Explicit approval for releases, production catalog changes, destructive ops, or real-device writes.
- Land everyday work on `dev`. Promote to `master` only after Hub preview validation.

## Tests and CI

- Name tests by behavior; Blueprint tests match YAML stems. Keep coverage when moving tests; update discovery/CI together.
- One reusable check set (`.github/workflows/checks.yml`) for push (`ci.yml`) and PR (`pr.yml`). Coverage gates live in `config/testing/*_thresholds.json`.
- Local coverage:

```sh
python -m tools.blueprints.run_coverage
npm ci --prefix dashboard
node tools/dashboard/run_coverage.mjs
```

- PR coverage bot updates one comment on same-repo PRs only (forks skip the write). Use `gh workflow run` / `gh run watch --exit-status` / `gh pr checks --watch`; report verified results.
