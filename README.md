# IMRITA E-water for Home Assistant

Read-only local telemetry for the IMRITA IMT-S4 water softener. Tested with the firmware profile shown as `PLus` in the E-water app and Home Assistant 2026.11.3.

## Entities

| Entity | Reading |
| --- | --- |
| Flow rate | Instantaneous water flow in L/min |
| Low salt | Whether the softener reports a salt shortage |
| Regenerating | Whether the softener reports that regeneration is in progress |

Home Assistant refreshes readings about every 10 seconds. A failed refresh or an omitted field makes the affected readings unavailable. Polling resumes automatically when the softener responds again. The softener operates independently of Home Assistant and the integration uses the local network without an E-water account. Accumulated usage and appliance controls are outside this release.

## Install

In HACS, open **Custom repositories**, add `havluj/imrita-water-softener-ha` as an **Integration**, and download **IMRITA E-water**. Restart Home Assistant. HACS requires a [public GitHub repository](https://www.hacs.xyz/docs/faq/private_repositories/).

For manual installation, copy `custom_components/imrita_ewater` from the release into the Home Assistant configuration directory's `custom_components` folder, then restart Home Assistant.

## Set up

Open **Settings → Devices & services → Add integration → IMRITA E-water** and enter your softener's IPv4 address. If DHCP assigns a new address, open the integration entry's menu, select **Reconfigure**, and enter the new address. The entity IDs remain tied to the same hardware.

Home Assistant needs to send UDP traffic to the softener on port 20015 and receive replies on local UDP port 20016. If you run Home Assistant in a container, use networking that routes traffic to the softener and delivers UDP 20016 to Home Assistant. Check for an existing process bound to UDP 20016 if setup reports a port conflict.

## Development

In a Python environment with Home Assistant 2026.11.3 installed, run `python -m unittest discover -s tests -v`.
