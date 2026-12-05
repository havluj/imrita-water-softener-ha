# IMRITA E-water task checklist

- [x] Record acceptance criteria and commit the requirements.
- [x] Document the initial design and dependencies.
- [ ] Obtain and fingerprint the E-water Android archive, then trace sign-in, discovery, model selection, and status.
- [ ] Verify normal authenticated access and read-only refresh on the owned IMT-S4. Compare with the app or display and document transport, session behavior, and field semantics.
- [ ] Update the design with the verified protocol and telemetry mapping. Begin implementation once the remaining gaps can be resolved without guessing the API contract or device capabilities.
- [ ] Build the original async client and parser tests.
- [ ] Build the config flow, runtime lifecycle, stable registry identifiers, and confirmed entities.
- [ ] Validate installation and config entry recovery in Home Assistant.
- [ ] Document compatibility, installation, setup, and offline behavior. Prepare HACS metadata and audit release files and history.
- [ ] Verify the user's GitHub destination and publish the versioned release.

## Resume

The requirements are committed. Start with the archive and app trace. The handoff identifies Android E-water version 2.0.65 and its expected base APK hash. The ignored workspace directory `.ewater-private/` is for the archive and inspection material. The ignored file `.ewater-credentials.json` is available for the test account's `username` and `password`. Use credentials only once the normal authentication path and destination have been traced. Git currently has no configured remote.
