# Security policy

Report suspected vulnerabilities privately to the repository maintainer using a private contact method listed on the [maintainer's profile](https://github.com/havluj). If you need contact details, open an issue asking how to reach the maintainer and leave out the vulnerability details.

Include the integration and Home Assistant versions, the affected feature, the potential impact, and enough detail to investigate. Use synthetic values in logs or examples. Remove account credentials, session tokens, device identifiers, private addresses, and household usage data before sharing.

Security fixes target the current integration version. Use a supported Home Assistant release so the Python libraries provided by Home Assistant receive security updates.

## What CI checks

The Security and tests workflow runs on pull requests, pushes to `main`, and weekly. It runs the integration tests, scans Python with Bandit, audits the resolved Home Assistant test dependencies with pip-audit, checks GitHub workflows with zizmor, and scans Git history with Gitleaks. Findings appear in the GitHub Actions run. Gitleaks redacts matching secrets in the logs. Rotate any confirmed exposed credential before cleaning up its Git history.

The dependency audit covers the Home Assistant version listed in `requirements-test.txt`. A deployed instance gets its installed libraries and updates from its own Home Assistant installation.

Home Assistant 2026.12.2 redirects `orjson` imports to the patched `meteorjson` fork. CI excludes the four listed `orjson` advisory IDs only after it verifies that redirect in the environment it audits. See the [Home Assistant security alert](https://alerts.home-assistant.io/alerts/orjson/).
