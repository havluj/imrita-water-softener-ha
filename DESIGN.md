# IMRITA E-water integration design

## Protocol selection

Trace the Android app's ordinary sign-in, account device list, and softener status refresh. Record the app version and base APK hash and keep the archive and extracted assets in an ignored directory. Follow the device type returned by normal discovery through to status parsing. Confirm the transport and which credentials or session material each step uses before making live requests.

Compare the owned unit's read-only status with the app or display. Record field names, types, scaling, units, missing values, and any reset behavior using sanitized observations. Select a local transport if the evidence supports an authenticated local read. Otherwise use the confirmed cloud flow and document its offline behavior. The presence of HTTP, MQTT, and WebSocket references in the app leaves each of these choices open.

## Integration structure

- Use `custom_components/imrita_ewater` for the Home Assistant integration.
- Keep the async client and parsing independent of Home Assistant. The client owns the confirmed sign-in, device discovery, and status flow and translates transport failures into connection and authentication errors. Use the config entry for the credentials required to resume a session after restart.
- Use the config flow to authenticate and select a confirmed supported device. Use its stable vendor identity for the config entry and device registry. Derive each entity's unique ID from that identity and a fixed telemetry key.
- Use a data update coordinator for periodic reads if the protocol uses polling. If the confirmed transport pushes changes, use a tracked subscription feeding the coordinator, with initial status, reconnect, and cleanup managed with the config entry lifecycle.
- Map validated telemetry to `sensor` and `binary_sensor` entities as appropriate for the confirmed values. Preserve legitimate zero and false readings and leave missing or stale fields unavailable.
- Use safe exception messages that omit credentials, raw account data, and device identifiers. Route expired credentials through Home Assistant reauthentication when the client cannot renew a session.

## Verification

Test the original parser with synthetic payloads. Validate config entry setup and duplicate handling, update failure and recovery, unload, and stable entity identity in Home Assistant. Check the real device during a normal read and compare it with the vendor app or appliance display. Choose and document the minimum supported Home Assistant version based on testing.

Home Assistant references [Config flow](https://contributors.home-assistant.io/core/integrations/config-flow/) and [Fetching data](https://contributors.home-assistant.io/core/integrations/fetching-data/).

Release reference [HACS integration requirements](https://www.hacs.xyz/docs/publish/integration/).
