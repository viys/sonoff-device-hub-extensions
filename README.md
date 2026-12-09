# SONOFF Device Hub Extensions

This repository contains the Home Assistant Blueprints, ZHA Quirks, Dashboard card records, and device catalog used by [SONOFF Device Hub](https://github.com/viys/sonoff-device-hub). Hub uses the catalog to show compatible extensions on each SONOFF device page.

## Blueprints

Blueprints are Home Assistant automation templates. Browse the YAML here, or select a compatible device in Hub to open the import flow.

- [Sync Average Temperature to SONOFF Thermostatic Devices](blueprints/automation/sonoff/remote_temperature_average_link_sonoff_thermostatic.yaml)
- [Sync Remote Sensor to SNZB-02DR2](blueprints/automation/sonoff/remote_source_link_snzb02dr2.yaml)
- [Link Door and Window Sensors to TP-WGZBA](blueprints/automation/sonoff/door_window_link_tp_wgzba.yaml)
- [Link TP-WGZBA Target Temperature to TRVs](blueprints/automation/sonoff/trv_target_temperature_link_tp_wgzba.yaml)

## ZHA Quirks and device catalog

- [Quirk sources](quirks/sonoff/) contain the custom Python scripts used by ZHA. Each script has a `SOURCE.json` record identifying its upstream source. [GitHub Actions compares the scripts with upstream](.github/workflows/quirk-monitor.yml).
- [Device records](devices/) define model matching and reference applicable extensions. Hub reads the [catalog index](registry/index.json) for device IDs and version maps. Update Quirk versions under `quirks` by directory path when the installable script changes.

## Dashboard cards

[TRV-ZBL Weekly Schedule](dashboard/upstream/trv-schedule-card.json) is the first curated upstream card for Zigbee2MQTT.

## Development

See [AGENTS.md](AGENTS.md) for layout, catalog commands, and contributor conventions. Blueprint tests: install PyYAML and Jinja2, then `python -B -m unittest discover -s tests` from `blueprints/`. Dashboard tests: `python -B -m unittest discover -s dashboard/tests` from the repository root.

## License

[Apache License 2.0](LICENSE). Third-party code retains its original license.
