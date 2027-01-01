# Install Green Electric HVAC

## Before you start

- Use Home Assistant 2026.8.0 or later and create a backup.
- Confirm that your Green Electric split air conditioner uses product ID
  `hw50w7qvxluhslkk`. Setup checks the product and its required data points.
- Have the **device ID and local key** ready. You need the local network
  address as well if discovery does not fill it in. Keep these details private.
- Setup still requires the device ID and local key. The integration cannot
  sign in to a Green Electric account or retrieve the key. Standard Tuya and
  Smart Life accounts are unsupported.
  See the local-key guide in [English](LOCAL-KEY.md) or
  [Deutsch](ERSTEINRICHTUNG.md) for the documented options and limits.
- If another integration already controls the unit, review
  [existing installations](#existing-installations) before proceeding.

## Marketplace on Home Assistant 2026.11 and later

1. Open **Settings > Marketplace** and search for **Green Electric HVAC**.
   Installing from the catalog does not require a GitHub connection.
2. If the repository is missing, allow time for the catalog to refresh or
   choose **Add from link** as a fallback and enter
   `https://github.com/Cappa83/green-electric-hvac`. Connect GitHub if
   prompted and select **Integration** if asked for a type.

   [![Open Green Electric HVAC in the Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Cappa83&repository=green-electric-hvac&category=integration)

3. Open the repository, select **Install** and follow the prompts. Restart
   Home Assistant if requested. Continue with [manual setup](#manual-setup).

See the [Home Assistant Marketplace guide](https://www.home-assistant.io/integrations/marketplace/)
for details about GitHub access and updates.

## HACS on Home Assistant 2026.8 through 2026.10

1. Open HACS 2.0 or later. Search for **Green Electric HVAC**. If it is
   missing, add the repository below as a custom integration.

   [![Open Green Electric HVAC in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Cappa83&repository=green-electric-hvac&category=integration)

2. Download the integration and restart Home Assistant.

## Manual setup

[Find your device ID and local key](LOCAL-KEY.md) ·
[Geräte-ID und lokalen Schlüssel finden](ERSTEINRICHTUNG.md)

1. Close the manufacturer app so that it does not hold a local connection
   to the air conditioner. Home Assistant must be able to receive the unit's
   discovery broadcasts on the local network.
2. If setup has not opened, go to **Settings > Devices & services**.
   Select the discovered unit or **Add integration > Green Electric HVAC**.

   [![Add Green Electric HVAC to Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=green_electric)

3. Enter or confirm the **Device ID** and **IP address or hostname**.
   Enter the unit's **Local key**. Leave **Protocol version** on **auto**
   unless you know the version. Leave **Poll only** off for local push updates.
4. Submit the form. Home Assistant checks that discovery matches the device
   ID, address and supported product ID. It connects to the unit to verify
   the required data points.
5. Confirm the detected profile and choose a name. The device page should
   show a climate entity and the settings available for your unit.

## Troubleshooting

- **Unsupported device during setup.** Verify the device ID and local address.
  Even manual setup requires local discovery. Check that broadcasts from the
  air conditioner reach Home Assistant. A different product or an incomplete
  set of required data points also stops setup.
- **Connection failed.** Check the local key, close other clients and try
  automatic protocol detection. Re-pairing the unit can change its local key.
- **Changed address or local key.** Update local access in the existing
  integration entry. Home Assistant verifies the unit again before applying
  changes. Normal startups and reloads can use the saved entry.

## Existing installations

The integration uses its own `green_electric` directory and configuration
entries. It does not import data or history from another integration.
If your current setup works, keep it in place until you have a migration
plan for entity references and automations. Never connect two local
integrations to the same physical unit at once.

Home Assistant shares Python libraries across integrations. Green Electric
accepts `tinytuya>=1.22.0,<2`. A compatible version already installed
can stay in place, so this update alone may leave 1.22.0 installed. Tuya
Local's installed manifest can narrow this range. Use separate devices and
gateways for each integration.
Check the [compatibility notes](PARALLEL-TESTS.md) before upgrading or
rolling back. Restart Home Assistant after changing the shared library.

## Updates and rollback

Read the release notes and create a backup before updating. Install the
update through the Marketplace or HACS and restart Home Assistant. Check
that the device is available and that its state updates. To roll back,
restore the Home Assistant backup taken before the update.
