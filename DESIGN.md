# IMRITA E-water integration design

## Verified protocol

The Android E-water 2.0.65 base APK matched the reference SHA-256. Its ordinary account sign-in and device list both worked over certificate-verified HTTPS. The registered IMT-S4 maps to the `PLus` product and the `device_soft_plus` parser. The app has separate product codes labelled `S4`, which did not answer the tested unit's local status request.

Directed IPv4 UDP discovery and status requests succeeded on the owned unit. Use the vendor's discovery request during config flow and require a successful status read from the identified device before creating the entry. The unit accepts requests on UDP 20015 and replies on UDP 20016. A status request using a dynamic receive port timed out. Use local UDP for initial setup and all live readings. Local polling has no session to renew.

The original async client will validate frame length, checksum, version, response type, source address, and device identity. Limit the client to discovery and status requests. Start with the one confirmed product code. Its status payload includes a five-byte field bitmap followed by packed values. Validate the entire payload before exposing any field.

The same status response includes settings. The app resolves the model field through its `device_soft_plus` model table, converts metric wire values for U.S. display, and maps the regeneration processing field to Wet Salt or Dry Salt. A fresh response agreed with the app on the model, resin volume, salt mode, and idle flow. Decode the two clock fields as separate hour and minute bytes and the time zone as a signed offset biased by eight hours. Use the appliance's clock and offset directly.

Expose settings as diagnostic sensors attached to the existing device, using the existing coordinator and stable per-setting keys. Keep volume in liters and hardness in mg/L regardless of the app display preference, and expose that preference separately. Report unsupported enum codes and invalid clocks individually as unavailable. The verified Plus settings screen sends writes through the vendor MQTT broker. A separate app profile has a UDP control path, but local settings writes, read-back, and field limits for this unit still need verification.

## Optional account and usage report

- Use the existing entry's options flow to connect, replace, or disconnect the account. Validate sign-in, match the account device by normalized hardware MAC and supported product ID, and fetch its report before saving changes. Store only the login in Home Assistant entry options and keep session tokens in memory. Treat Home Assistant storage and backups as sensitive.
- Use Home Assistant's HTTP client with certificate verification, no redirects, bounded requests, and sanitized failures. Use the vendor's sign-in, account device list, and usage report endpoints. Send the Home Assistant time zone's current offset in the same minutes-west convention as the app. Retry an expired or rejected cached session once with a fresh sign-in and device lookup.
- Give the report an independent 30-minute coordinator. Add the cloud entities only with an account and refresh them in an entry-owned background task. Cloud failure makes these entities unavailable. LAN readings use a 5-second poll. If an account is linked, both coordinators can recover independently when a source is down at Home Assistant startup.
- The live response had ISO daily dates in `monthdata` and four-digit years in `yeardata`. Reproduce the app's Week and Month totals from the last 7 and 30 daily entries and its Year total from the last 12 entries of `yeardata`. The app truncates each entry to whole liters for these sums. Keep the vendor precision and dates in the daily and yearly series attributes. An empty series has no reading. Reject malformed, duplicate, or unordered series.
- Expose the usage totals and latest reported day as volume sensors, with dated rows in attributes on the latest day and Year report. Use stable IDs tied to the existing device. Recorder can track sensor changes going forward. Vendor rows remain available as attributes for charts and automations and are not written retroactively to Recorder as cumulative meter readings.

## Home Assistant lifecycle

- One config entry represents one softener. Ask for its IPv4 address, use the discovered MAC as the stable config entry and device registry identity, and derive entity IDs from this identity and fixed telemetry keys. A reconfiguration flow probes the new address and verifies the same identity.
- Share a lock across the integration's network requests. Each exchange binds the fixed receive port and closes its socket after the response, timeout, or cancellation. Serializing exchanges prevents config flows and multiple entries from competing for the port.
- Use a local data update coordinator per entry with a 5-second polling interval and a bounded response timeout. The usual Home Assistant retry paths handle setup and polling failures. Entries need only their address and stable identity to resume local polling after restart.
- Expose flow in L/min using the app's metric scaling of 0.1 L/min per count. Use the independent valve field for open or closed. Operating states 2 and 3 indicate water production and regeneration respectively. Report low power from alarm bit 0, leak from either bit 5 or bit 6, and low salt from bit 7. Preserve the existing salt and regeneration entity IDs. Use unavailable for absent fields, unknown operating modes, and failed refreshes.
- Local status provides a single accumulated-flow value with unverified scale and reset semantics. Leave that field out of local consumption estimates. Use synthetic fixtures for the confirmed telemetry, packet structure, and cloud responses.

## Verification

Compare app or appliance readings with the local response. Verify Home Assistant config entry setup, duplicate prevention, reconfiguration, availability after a lost response, recovery, unload, and stable identity after reload. Document the minimum tested Home Assistant version and the UDP network requirements.

Home Assistant references [Config flow](https://contributors.home-assistant.io/core/integrations/config-flow/), [Fetching data](https://contributors.home-assistant.io/core/integrations/fetching-data/), and [Reconfiguration](https://contributors.home-assistant.io/core/integrations/reauth-reconfigure/).

Release reference [HACS integration requirements](https://www.hacs.xyz/docs/publish/integration/).
