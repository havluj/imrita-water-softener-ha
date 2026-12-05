# IMRITA E-water for Home Assistant

Read-only local telemetry and settings for the IMRITA IMT-S4 water softener. Tested with the E-water `PLus` protocol profile, the `S40` settings model, and Home Assistant 2026.11.3 and 2026.12.0.

> **Disclaimer:** This project is fully vibe-coded with AI and has had no human code review. It is experimental. Automated tests cover the protocol parser and run separately from the live Home Assistant checks.

## Entities

| Entity | Reading |
| --- | --- |
| Flow rate | Instantaneous water flow in L/min |
| Valve position | Whether the device reports the valve open |
| Water production | Whether the softener reports water production |
| Low salt | Whether the softener reports a salt shortage |
| Regenerating | Whether the softener reports that regeneration is in progress |
| Leak | Whether the softener reports a micro-leak or a leak that triggered valve closure |
| Low power | Whether the softener reports a low-power alarm |

Home Assistant refreshes readings about every 10 seconds. A failed refresh or an omitted field makes the affected readings unavailable. Polling resumes automatically when the softener responds again. The softener operates independently of Home Assistant and the integration uses the local network without an E-water account.

## Softener settings

Open the softener's device page in Home Assistant and look under **Diagnostic** for these read-only entities.

| Settings | Readings |
| --- | --- |
| Softener configuration | Settings model, wet or dry salt regeneration, resin volume (L), and water hardness (mg/L) |
| Regeneration | Start time on the softener's clock, interval (days), and refill, upstream regeneration, downstream regeneration, rinse, and backwash durations (minutes) |
| Water use and valve | Single-use volume limit (L), single-use duration limit (minutes), automatic water restoration delay (seconds), and automatic valve closing setting (days) |
| Display and clock | The app's metric or US customary preference, the softener's clock, and its UTC offset |

Settings share the existing local poll. Volumes and hardness use metric units in Home Assistant. For changes, use the E-water app or the appliance controls. A local settings write and read-back path for this device profile still needs verification.

## Consumption history

The E-water app draws its daily consumption chart and week, month, and year totals from the vendor server. The local status reply has an instantaneous flow reading and a single accumulated-flow field. Its scale and reset behavior remain unverified. Daily totals and app history are currently available in E-water.

## Install

Use manual installation for the current test build. Copy `custom_components/imrita_ewater` from the source or test ZIP into the Home Assistant configuration directory's `custom_components` folder, then restart Home Assistant.

To upgrade, replace the existing integration files and restart Home Assistant. The existing config entry and entity IDs carry over. Version 0.3.0 adds the settings entities automatically.

After the public release, open **Custom repositories** in HACS, add `havluj/imrita-water-softener-ha` as an **Integration**, and download **IMRITA E-water**. Restart Home Assistant.

## Set up

Open **Settings → Devices & services → Add integration → IMRITA E-water** and enter your softener's IPv4 address. If DHCP assigns a new address, open the integration entry's menu, select **Reconfigure**, and enter the new address. The entity IDs remain tied to the same hardware.

Home Assistant needs to send UDP traffic to the softener on port 20015 and receive replies on local UDP port 20016. If you run Home Assistant in a container, use networking that routes traffic to the softener and delivers UDP 20016 to Home Assistant. Check for an existing process bound to UDP 20016 if setup reports a port conflict.

## Tests

The automated suite uses synthetic UDP frames and status payloads. It checks request encoding, response validation, flow scaling, valve position, operating modes, alarm flags, settings decoding, and handling of missing and malformed data. It requires no softener or E-water account. Run it in a Python environment with Home Assistant 2026.11.3 installed.

```sh
python -m unittest discover -s tests -v
```

Separately, a live smoke test verified setup, duplicate prevention, reconfiguration, unavailable states, recovery from simulated connection loss, unload, and restart on Home Assistant 2026.11.3 and 2026.12.0. The v0.1.0 to v0.2.0 upgrade passed on Home Assistant 2026.11.3. Idle flow, nonzero flow, and water production matched the vendor display during normal use. Active regeneration and alarm states have synthetic test coverage and still need live confirmation. Publication is on hold for further testing.
