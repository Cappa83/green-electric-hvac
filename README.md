# Green Electric HVAC for Home Assistant

<!-- ha-marketplace:exclude-start -->
<p align="center">
  <img src="custom_components/green_electric/brand/logo@2x.png" width="180" alt="Green Electric manufacturer-app icon">
</p>

[![HACS validation](https://github.com/Cappa83/green-electric-hvac/actions/workflows/hacs-validate.yml/badge.svg)](https://github.com/Cappa83/green-electric-hvac/actions/workflows/hacs-validate.yml)
[![hassfest](https://github.com/Cappa83/green-electric-hvac/actions/workflows/hassfest-validate.yml/badge.svg)](https://github.com/Cappa83/green-electric-hvac/actions/workflows/hassfest-validate.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE.md)
<!-- ha-marketplace:exclude-end -->

Control a Green Electric split air conditioner over your local network.
Set the operating mode, target temperature, fan speed and airflow direction
in Home Assistant. The integration also exposes display and sound settings,
sleep mode and fault indicators.

> [!IMPORTANT]
> You need the **device ID and local key** for your air conditioner.
> This integration supports manual setup only. It cannot sign in to a Green
> Electric account or retrieve a local key for you.

**Device ID and local key:** [English setup guide](docs/LOCAL-KEY.md) ·
[Deutsche Anleitung](docs/ERSTEINRICHTUNG.md). The tested manufacturer export
contained device IDs, but no local key. Keep your existing pairing.

## Supported devices

Only Green Electric split units with product ID `hw50w7qvxluhslkk` and the
[matching data points](custom_components/green_electric/devices/green_electric_hvac.yaml)
are supported. The integration checks the device ID, address and product
reported on your network, then verifies the required data points. Other
manufacturers and standard Tuya or Smart Life accounts are outside its scope.

<!-- ha-marketplace:exclude-start -->
## Installation

Back up Home Assistant first. On Home Assistant 2026.11 or later, open
**Settings > Marketplace** and search for **Green Electric HVAC**. If it is
missing, use **Add from link** with
`https://github.com/Cappa83/green-electric-hvac` and select **Integration**.

[![Open Green Electric HVAC in the Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Cappa83&repository=green-electric-hvac&category=integration)

On Home Assistant 2026.8 through 2026.10, use HACS 2.0 or later.

[![Open Green Electric HVAC in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Cappa83&repository=green-electric-hvac&category=integration)

Install the integration and restart Home Assistant if prompted.

[![Add Green Electric HVAC to Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=green_electric)
<!-- ha-marketplace:exclude-end -->

## Manual setup

1. Close the manufacturer app. Check that Home Assistant can discover the
   unit on the local network.
2. Open **Green Electric HVAC** under **Settings > Devices & services**.
   Add the integration if setup has not opened automatically.
3. Enter or confirm the device ID and local address, then enter the local
   key. Leave the protocol version on **auto** unless you know the version.
4. Confirm the detected profile and name the air conditioner.

See the [local-key guide](docs/LOCAL-KEY.md) before setup and the
[installation guide](docs/INSTALLATION.md) for troubleshooting,
updates and rollback.

## Existing installations

Green Electric HVAC uses its own `green_electric` domain. It leaves entries
from other integrations untouched and does not migrate entities or history.
Use only one local integration per physical unit to avoid conflicting
connections. Green Electric HVAC accepts TinyTuya 1.x from 1.22.0 onward
(`tinytuya>=1.22.0,<2`). When running Tuya Local alongside it, use a version
that satisfies both manifests. Prefer 1.22.1 or later for its connection
fixes when all installed integrations allow it. See the
[parallel operation checks](docs/PARALLEL-TESTS.md).

## Privacy and support

Home Assistant stores the device ID, local key and connection settings in the
configuration entry. Commands and status updates travel directly between
Home Assistant and the appliance. The appliance may still contact the
manufacturer independently.

Report reproducible bugs in [GitHub Issues](https://github.com/Cappa83/green-electric-hvac/issues).
Remove credentials, device IDs, local addresses and private information from
reports and logs. See [Privacy and security](docs/PRIVACY-AND-SECURITY.md)
and the [security policy](SECURITY.md) for private vulnerability reporting.

## Technical origin and license

Green Electric HVAC is an independent, manufacturer-specific fork of
[make-all/tuya-local](https://github.com/make-all/tuya-local). Credit for the
local-protocol foundation goes to Jason Rumney and the upstream contributors.
See [Acknowledgements](ACKNOWLEDGEMENTS.md) and the [MIT license](LICENSE.md)
for the original copyright notices and credits.

Green Electric, Tuya, Smart Life, Home Assistant and HACS are trademarks of
their respective owners. This community project is independent of those
companies and projects.
