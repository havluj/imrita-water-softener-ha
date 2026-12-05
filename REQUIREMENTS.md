# IMRITA E-water integration requirements

## Scope

Build a read-only Home Assistant custom integration for the IMRITA IMT-S4. Use the Android E-water app as the protocol reference and validate telemetry on an owned IMT-S4. Physical controls and normal softener operation must remain available when Home Assistant is stopped or disconnected. Valve control, starting regeneration, and Wi-Fi changes are outside this milestone.

## Acceptance criteria

| ID | Requirement and acceptance check |
| --- | --- |
| R1 | Trace normal E-water sign-in, device discovery, model selection, and status refresh. Verify the supported model mapping, authenticated device scope, and transport on the owned unit before choosing a backend. |
| R2 | Complete a live read-only exchange and compare representative values against E-water or the appliance display. Evaluate instantaneous flow, accumulated usage, low salt, and regeneration status. Expose a value only after confirming its meaning, units, and behavior, including the conditions under which it is missing or resets. |
| R3 | Install under `custom_components` and set up through a Home Assistant config flow. Report invalid credentials and connection failures clearly. Prevent duplicate device entries and use stable registry identifiers independent of display name and IP address. |
| R4 | Recover from connection loss, session expiry, and Home Assistant restart. Mark stale or missing telemetry unavailable. Use bounded timeouts and retry behavior appropriate to the confirmed transport. Verify that unloading an entry releases its resources. |
| R5 | Keep household network details, device identifiers, credentials, raw account data, app archives, and extracted app assets out of Git history, logs, examples, and release artifacts. Use original client code and synthetic parser fixtures. |
| R6 | Test confirmed telemetry parsing, including malformed and incomplete payloads. Validate Home Assistant setup, availability and recovery, and stable IDs. Document the verified model, install and setup steps, minimum tested Home Assistant version, and offline behavior. Retain a confirmed local read path if one exists. |
| R7 | Prepare a versioned release installable as a HACS custom repository. Verify the GitHub owner and repository before publishing. Audit the release contents and tracked history for private material. |
| R8 | Expose valve position, water production, regeneration, leak, salt shortage, and low power as read-only Home Assistant binary sensors. Preserve existing entity IDs and mark unavailable readings individually. Document whether the local connection can supply the app's daily usage report. |
| R9 | Expose the settings model, salt mode, resin volume, water hardness, regeneration schedule and phase durations, water use limits, automatic valve timings, unit preference, and device clock and time zone as Home Assistant entities. Read them through the existing local status request. Use the confirmed units and mappings, preserve zero settings, and mark missing or invalid values individually unavailable. |
| R10 | Keep appliance control and settings local. Enable editing only after confirming a local write and read-back path for this device profile, including allowed values, effects on related settings, and failure handling. Keep settings viewable while local editing is pending. |
| R11 | Allow users to link, replace, or remove an E-water account from an existing softener entry in Home Assistant. Require a matching account device and a successful report request before saving credentials. Require no account for setup or local operation. |
| R12 | Expose E-water's rolling 7-day, 30-day, and 12-month usage totals in liters and make the dated daily and monthly usage records available to Home Assistant dashboards and automations. Use the vendor report's confirmed semantics. Treat incomplete or invalid data explicitly. |
| R13 | Refresh the optional report independently of LAN telemetry. Recover from an expired session or temporary cloud outage and mark report entities unavailable on failure. Protect credentials and account responses from logs, diagnostics, Git, and test fixtures. Verify the opt-in, failure, and removal workflows with automated tests and compare an authorized live report with the app's calculation. |

## Evidence still needed

The app contains multiple softener paths. The actual device type, status transport, account session behavior, field semantics, and availability of a local read path require confirmation. Choose the transport and entity metadata after resolving those gaps. The GitHub release destination also needs verification.
