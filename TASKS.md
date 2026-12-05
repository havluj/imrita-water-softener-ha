# IMRITA E-water task checklist

- [x] Record acceptance criteria and commit the requirements.
- [x] Document the initial design and dependencies.
- [x] Obtain and fingerprint the E-water archive and trace sign-in, discovery, product mapping, and status.
- [x] Verify HTTPS sign-in and account discovery. Trace and verify directed LAN discovery and read-only status on the owned IMT-S4.
- [x] Update the design with the verified product, local transport, and supported telemetry.
- [x] Compare idle flow and settings with E-water. The fresh local response agreed with the app on idle flow, settings model, regeneration processing, and resin volume.
- [x] Compare nonzero flow and water production with the vendor display during normal use. The reported flow values and active water-production state matched local reads, which also captured the idle-to-production transition.
- [ ] Compare active regeneration and alarm states with E-water or the appliance display when they occur during normal use. Accumulated usage remains deferred until the local counter's scale and reset behavior are verified.
- [x] Build the original async UDP client and synthetic parser tests.
- [x] Build the config flow, runtime lifecycle, stable registry identifiers, and confirmed entities.
- [x] Implement read-only valve position, water production, leak, and low-power entities. Test all operating modes, both leak flags, and missing fields. Verify all seven entities on Home Assistant 2026.11.3 using live status and synthetic active indicators.
- [x] Trace the app's daily usage report to its server-side dated data. Verify the HTTPS report for the registered softener and reproduce the app's week, month, and year totals. Document the lack of daily history in the local integration.
- [x] Release v0.2 with local polling. The current optional account work is tracked below.
- [x] Validate Home Assistant 2026.11.3 against the live unit. Setup, duplicate prevention, reconfiguration, recovery from simulated loss, unload, and a full restart passed.
- [x] Repeat the parser suite and live smoke test on Home Assistant 2026.12.0.
- [x] Upgrade from v0.1.0 to v0.2.0 in a saved Home Assistant config. All three existing entity IDs and the config entry stayed intact. Four new entities loaded and read live status.
- [x] Document compatibility, installation, setup, and offline behavior. Add HACS metadata.
- [x] Verify the GitHub destination belongs to the authenticated user.
- [x] Audit the tracked history for household identifiers and credentials, verify that the v0.2.0 ZIP matches the committed integration files, and test fresh installations.
- [x] Prepare the local v0.2.0 release tag, installation ZIP, and release notes.
- [ ] Finish further testing before making the repository public and publishing the release. GitHub publishing still needs an authenticated CLI session.

## Resume

The integration is implemented and the live Home Assistant smoke test passed. The archive and private verification helpers are under the ignored `.ewater-private/` directory. Run the synthetic tests using the command in the README. The verified release destination is `havluj/imrita-water-softener-ha`. The local `v0.2.0` tag has a test archive at `.ewater-private/imrita-ewater-v0.2.0.zip` and draft release notes at `.ewater-private/release-v0.2.0.md`.

## Local settings

- [x] Trace the Plus app settings screen and compare its field order, units, and conversions against the local status reply.
- [x] Decode settings and register diagnostic sensors without another poll or account.
- [x] Test decoding with synthetic fixtures. A live v0.2.0 to v0.3.0 upgrade on Home Assistant 2026.12.0 kept all seven existing entity IDs, added 18 available settings, and recovered from an omitted settings response.
- [x] Document supported settings and manual upgrade instructions. Prepare the ignored `.ewater-private/imrita-ewater-v0.3.0.zip` test build.
- [ ] Verify whether this product accepts single-field local writes. Confirm ranges, interactions, and read-back before implementing controls.

## Optional E-water account

- [x] Record and commit opt-in account and report requirements before implementing.
- [x] Confirm HTTPS report shape and compare with the app calculation. Correct the earlier interpretation of the year-labeled series.
- [x] Document account, report, and availability design.
- [x] Implement the read-only HTTPS client and test report parsing, account-device matching, expiry, and request failures.
- [x] Add account options, independently scheduled updates, and usage entities. Synthetic tests passed on Home Assistant 2026.11.3 and 2026.12.0, including link, invalid replacement, outage and recovery, restart, and unlink.
- [x] Document setup, usage windows, and privacy. Match the app calculation against the live report and verify live Home Assistant 2026.12.0 setup, link, usage entities, and unlink. Build the manual install archive at `.ewater-private/imrita-ewater-v0.4.0.zip`.
