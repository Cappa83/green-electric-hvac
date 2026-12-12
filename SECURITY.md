# Security policy

## Supported versions

Security fixes target the latest published release of Green Electric HVAC and
the current default branch. Older builds are unsupported.

## Reporting a vulnerability

Do not open a public issue for a vulnerability or exposed secret. Use
[GitHub private vulnerability reporting](https://github.com/Cappa83/green-electric-hvac/security/advisories/new).
Include the affected version, impact, and reproducible steps, but redact all
account data, device IDs, local addresses, verification codes, sessions,
application credentials, and local keys.

## Sensitive data

The following must never be committed, logged, or attached to an issue:

- OEM application signing material or shared secrets
- Email addresses and one-time verification codes
- Cloud sessions, tokens, user IDs, and household metadata
- Device IDs, local addresses, and per-device local keys
- Traffic captures containing account or device credentials

Deleting a public commit does not make a leaked secret safe. Rotate or revoke
the exposed value and re-pair affected devices where required.

## Account-onboarding boundary

Version 0.1.0 uses manual setup with local credentials. No account service is
configured. The public integration contains no reusable OEM signing key.
Any future provisioning service must expose only the fixed Green Electric onboarding
operations, filter unsupported products, expire transient state, rate-limit
requests, suppress sensitive logs, and use TLS. Its operator, retention,
transport, failure modes, and incident channel must be disclosed before the
endpoint is activated.

The complete model is documented in
[Privacy and security](docs/PRIVACY-AND-SECURITY.md).

## Third-party foundation

Parts of the local protocol implementation originated in the separately
maintained [make-all/tuya-local](https://github.com/make-all/tuya-local)
project. A vulnerability proven to exist unchanged in that foundation should
also be reported privately to its maintainers.
