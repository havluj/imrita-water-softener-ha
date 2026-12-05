# IMRITA E-water integration design

## Verified protocol

The Android E-water 2.0.65 base APK matched the reference SHA-256. Its ordinary account sign-in and device list both worked over certificate-verified HTTPS. The registered IMT-S4 maps to the `PLus` product and the `device_soft_plus` parser. The app has separate product codes labelled `S4`, which did not answer the tested unit's local status request.

Directed IPv4 UDP discovery and status requests succeeded on the owned unit. Use the vendor's discovery request during config flow and require a successful status read from the identified device before creating the entry. The unit accepts requests on UDP 20015 and replies on UDP 20016. A status request using a dynamic receive port timed out. Use local UDP for the integration and keep the vendor account out of Home Assistant setup. Session expiry is specific to the cloud account check and the local integration has no session to renew.

The original async client will validate frame length, checksum, version, response type, source address, and device identity. Limit the client to discovery and status requests. Start with the one confirmed product code. Its status payload includes a five-byte field bitmap followed by packed values. Validate the entire payload before exposing any field.

The same status response includes settings. The app resolves the model field through its `device_soft_plus` model table, displays resin volume in liters in metric mode, and maps the regeneration processing field to Wet Salt or Dry Salt. A fresh response agreed with the app on those three settings and on idle flow. These settings are available to read in the protocol, while the integration currently exposes the telemetry listed in the README. The app obtains usage history from its server and the local reply supplies a single accumulated-flow field.

The app's history request also worked over HTTPS for the softener found through account discovery. The response contained dated daily and monthly records, and summing the same windows as the app reproduced its displayed week, month, and year totals. This verifies the cloud report independently of the unverified local accumulated-flow field.

## Home Assistant lifecycle

- One config entry represents one softener. Ask for its IPv4 address, use the discovered MAC as the stable config entry and device registry identity, and derive entity IDs from this identity and fixed telemetry keys. A reconfiguration flow probes the new address and verifies the same identity.
- Share a lock across the integration's network requests. Each exchange binds the fixed receive port and closes its socket after the response, timeout, or cancellation. Serializing exchanges prevents config flows and multiple entries from competing for the port.
- Use one data update coordinator per entry with a 10-second polling interval and a bounded response timeout. The usual Home Assistant retry paths handle setup and polling failures. Entries need only their address and stable identity to resume polling after restart.
- Expose flow in L/min using the app's metric scaling of 0.1 L/min per count. Use the independent valve field for open or closed. Operating states 2 and 3 indicate water production and regeneration respectively. Report low power from alarm bit 0, leak from either bit 5 or bit 6, and low salt from bit 7. Preserve the existing salt and regeneration entity IDs. Use unavailable for absent fields, unknown operating modes, and failed refreshes.
- The app draws its daily report from the server's dated usage entries. Local status provides a single accumulated-flow value with unverified scale and reset semantics. Defer consumption history until its data source and semantics are verified. Use synthetic fixtures for the confirmed telemetry and packet structure.

## Verification

Compare app or appliance readings with the local response. Verify Home Assistant config entry setup, duplicate prevention, reconfiguration, availability after a lost response, recovery, unload, and stable identity after reload. Document the minimum tested Home Assistant version and the UDP network requirements.

Home Assistant references [Config flow](https://contributors.home-assistant.io/core/integrations/config-flow/), [Fetching data](https://contributors.home-assistant.io/core/integrations/fetching-data/), and [Reconfiguration](https://contributors.home-assistant.io/core/integrations/reauth-reconfigure/).

Release reference [HACS integration requirements](https://www.hacs.xyz/docs/publish/integration/).
