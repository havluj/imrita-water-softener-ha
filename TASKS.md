# IMRITA E-water task checklist

- [x] Record acceptance criteria and commit the requirements.
- [x] Document the initial design and dependencies.
- [x] Obtain and fingerprint the E-water archive and trace sign-in, discovery, product mapping, and status.
- [x] Verify HTTPS sign-in and account discovery. Trace and verify directed LAN discovery and read-only status on the owned IMT-S4.
- [x] Update the design with the verified product, local transport, and supported telemetry.
- [ ] Compare live readings with the app or display. Confirm accumulated-flow units and reset behavior before adding a usage entity.
- [ ] Build the original async UDP client and synthetic parser tests.
- [ ] Build the config flow, runtime lifecycle, stable registry identifiers, and confirmed entities.
- [ ] Validate installation and config entry recovery in Home Assistant.
- [ ] Document compatibility, installation, setup, and offline behavior. Prepare HACS metadata and audit release files and history.
- [ ] Verify the user's GitHub destination and publish the versioned release.

## Resume

The APK and private results are in the ignored `.ewater-private/` directory. The status framing and product mapping have been verified on the live unit. Implement the local UDP client using the design. Compare current telemetry with the app or display when available. The integration will require the softener's IPv4 address at setup and uses the discovery response to obtain its identity. Git currently has no configured remote.
