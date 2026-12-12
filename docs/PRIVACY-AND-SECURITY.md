# Privacy and security

## Manual setup in version 0.1.0

Home Assistant listens for local device discovery broadcasts. During setup it
checks that the device ID, address and product match the selected Green Electric
split air conditioner. The integration uses the local key to connect to the
unit and read its data points.

The configuration entry contains the device ID, local key, address, protocol
version and other device settings. Home Assistant needs these values after a
restart. Protect the configuration directory and its backups.

The integration does not ask for a Green Electric account, request a
verification code or connect to a provisioning service in this release.
Local control and status updates use the device's network connection. The
appliance may independently contact its manufacturer's cloud.

## Account setup is disabled

The [account setup design](OEM-ONBOARDING.md) describes a possible future
service. No endpoint is configured in the public integration. Before an
account option can be offered, the operator must disclose the data it
processes, retention limits and a contact for incidents.

## Reporting problems

- Remove device IDs, addresses, local keys, account information and other
  household identifiers before sharing any report or diagnostic file.
- Report vulnerabilities through the [security policy](../SECURITY.md).
- If a local key may have been disclosed, re-pair the device and update its
  credentials in Home Assistant.
