# Green Electric HVAC setup – device ID and local key

[Deutsch](ERSTEINRICHTUNG.md) · [Installation](INSTALLATION.md) · [Back to overview](../README.md)

**For v0.1.4 you need the device ID, current local key and LAN address of the
same unit.** The local key is the secret used to communicate with that unit
over your network. An email code, Wi-Fi password or cloud API key cannot
replace it. Product ID `hw50w7qvxluhslkk` identifies the supported
[Green Electric profile](../custom_components/green_electric/devices/green_electric_hvac.yaml).
Several units can share the product ID. Each needs its own credentials.

> **Only have the SmartLife-SmartHome manufacturer app?** Version 2.1.2
> showed the device ID. The device export we tested contained no local key.
> We have not verified a generally available way for a new owner to obtain
> that key using the app account alone. Keep the existing pairing while you
> check the options below.

## Where to start

| Your situation | What you can do | Costs and limits |
| --- | --- | --- |
| You have the ID and current key. | [Set up Home Assistant](#set-up-home-assistant). | The integration needs no cloud subscription for local control. |
| You already manage the unit through a local integration. | [Reuse existing credentials](#reuse-existing-credentials). | No new service required. A masked value is insufficient for migration. |
| Your own authorized Tuya project lists the unit. | [Query the device API](#query-the-device-api). | Stay within the permissions you have. Check quotas, expiry and potential charges first. |
| You only have the manufacturer app. | [Find the ID](#find-the-device-id-in-the-manufacturer-app) and [ask the operator](#ask-the-app-operator). | Preview is enough for the ID. Key access is not guaranteed. |
| You are considering another app or data sharing. | [Check eligibility](#other-apps-and-data-sharing). | No confirmed key retrieval route for this model. Avoid buying a service on speculation. |

## Find the device ID in the manufacturer app

Tested with [SmartLife-SmartHome by ACSmart](https://play.google.com/store/apps/details?id=com.tcl.smarthome)
for Android, version **2.1.2**, package `com.tcl.smarthome`.

1. From your profile, open **Settings → Privacy Policy Management → Export Device Data**.
2. On **Select Device**, select just one of your units and tap **Next Step**.
3. Read **Device ID** in **Preview**. To distinguish similar units, match
   **Device MAC Address** to the device list in your router. Use the router
   to find the unit's current local IPv4 address.
4. Leave the preview. **You do not need to request a file to see the ID.**

The real account listed three units. We opened previews for two, confirmed
an export for one by email code and checked the complete ZIP delivered by
the service. The three worksheets in the Excel file included the device ID,
IP and MAC addresses, firmware versions and events. **Neither the local key
nor the product ID was present.** The code confirmed the export. We tested
the device export in this app version only. A full personal data request is
a separate process.

## Reuse existing credentials

- **Green Electric HVAC already works.** Keep the entry. If the IP address
  changes, open the entry's options. In v0.1.4 the required key field is
  prefilled. Leave it unchanged.
- **You administer another local integration.** Check your password manager
  or that integration's documented device settings. Reuse an ID and key only
  if both are available in full for this exact device. A display name alone
  cannot establish the match.
- **You already have your own [TinyTuya](https://github.com/jasonacox/tinytuya) device list.**
  In a private `devices.json`, use `id` and `key` from the same record.
  Check that it represents the current pairing. This file contains secrets.
  Open it locally and keep its contents out of terminal output and support reports.

If the key is hidden, incomplete or stale, keep the working installation.
Back up Home Assistant before switching. Once you have all the details,
disconnect the old local client before connecting the new one. Avoid running
two local integrations against the same physical unit.

## Query the device API

This route requires **an existing project authorized for your unit**. Tuya
documents the fields. We have not verified that an arbitrary Green Electric
account will receive an unmasked key.

1. Open your project on the [Tuya Developer Platform](https://platform.tuya.com/).
   Select the correct data center, then choose the associated asset and
   availability zone under
   [Devices → All Devices](https://developer.tuya.com/en/docs/iot/view-the-device-list?id=Ka47201wc9ohp).
   Locate your unit and copy its **Device ID**. Compare it with the ID in the
   app if available. Stop if you cannot establish the match.
2. Open **Cloud → [API Explorer](https://developer.tuya.com/en/docs/iot/api-debugging?id=Ka6yniaizeiiu)**.
   Select the same project, regional endpoint and a service you already have
   access to. Use **one** of the queries authorized for your project.
3. Enter the indicated parameter and choose **Submit Request → Debugging Result**.

| Query | Input | Fields to check on `success: true` |
| --- | --- | --- |
| [Query Device Details](https://developer.tuya.com/en/docs/cloud/3829469013?id=Kcp2l2v9wma0m) · `GET /v2.0/cloud/thing/{device_id}` | `device_id` = device ID | `result.id`, `result.product_id`, `result.local_key` |
| [Get the device information](https://developer.tuya.com/en/docs/cloud/d00d20c097?id=Kag2xtiyewd3r) · `GET /v1.0/iot-03/devices/{device_id}` | `device_id` = device ID if your project has access to this exact version | The same three fields in the `result` object |
| [Get User's Device List](https://developer.tuya.com/en/docs/cloud/ad2823ae46?id=Kconjtzq1vk1q) · `GET /v1.0/users/{uid}/devices` | `uid` = [UID of your linked account](https://developer.tuya.com/en/docs/iot/smart-home-quick-start?id=Kbvwrxn6mngbd) | Locate your unit in the list. Read `id`, `product_id` and `local_key` from the same `result[i]` item. |

**Check the device ID and exact product ID** `hw50w7qvxluhslkk` before using the
key. Neither `uid` nor `uuid` is the device ID. Use only a complete, current
`local_key`. The documentation examples mask values. Stop if access is denied,
the service has expired, the device does not match or the key is missing or
masked. The cloud response's `ip` field is unreliable as a LAN address.

## Ask the app operator

The [app operator](https://qin.tuyacn.com/app-agreement/auto/534/latest/1/2/smart/app/package/534/privacyUrl_1679304392933.html)
lists **Me → FAQ & Feedback**. You can also use the current
[App support contact on Google Play](https://play.google.com/store/apps/details?id=com.tcl.smarthome).
Include the exact model from the unit's label, your country and app version.
Ask specifically about local control.

> How can I obtain the current LAN key (local key) for my own Green Electric
> unit through my account? Does this model support an authorized account link
> with read access to the device ID and full local key? Are there any charges?

Omit credentials. If the operator offers only cloud control, an ID or device
status reports, you still need a local key for v0.1.4.

## Other apps and data sharing

- **Smart Life or Tuya Smart.** Tuya documents different ways to
  [link an OEM app and a Smart Life account](https://developer.tuya.com/en/docs/iot/link-devices?id=Ka471nu1sfmkl).
  No alternative pairing has been confirmed for this Green Electric unit.
  Another brand using the same product ID does not establish compatibility.
  Only consider switching if the manufacturer explicitly supports your exact
  model and you have decided to re-pair it. Re-pairing can invalidate the key.
- **OEM partners.** [OAuth login](https://developer.tuya.com/en/docs/iot/authorization-code-page-usage?id=Kdkyz44dz6a7r)
  requires a cloud project with login authorization enabled for the specific
  app. Creating an empty project does not grant access to your units.
- **EU enterprises.** [EU Device Data Sharing](https://developer.tuya.com/en/docs/iot/device_data_sharing_usage?id=Kex4vski8ylak)
  requires a verified enterprise account, user and app owner authorization,
  and a cloud service that may incur fees. The documentation describes device
  messages. It does not confirm delivery of local keys.
  [TCL's data disclosure](https://www.tcl.com/eu/en/legal/data-act/user-information-on-commercial-air-conditioner)
  lists key information as unavailable for specific TCD/TCC units. That
  statement applies to the models listed there.

## Set up Home Assistant

1. Install **Green Electric HVAC** through the
   [Marketplace](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Cappa83&repository=green-electric-hvac&category=integration)
   on Home Assistant 2026.11 or later, or through
   [HACS 2.0 or later](https://my.home-assistant.io/redirect/hacs_repository/?owner=Cappa83&repository=green-electric-hvac&category=integration)
   on 2026.8 through 2026.10. Follow any restart prompts.
2. Close the manufacturer app. Home Assistant must receive the unit's LAN
   discovery broadcasts even if you know the IP address.
3. Start the first setup yourself at **Settings → Devices & services →
   Add integration → [Green Electric HVAC](https://my.home-assistant.io/redirect/config_flow_start/?domain=green_electric)**.
   In v0.1.4 background discovery starts when an entry loads.

| Field in “Configure local access” | What to enter |
| --- | --- |
| Device ID | The ID of this specific unit |
| IP address or hostname | Current local IPv4 address from your router or a name resolving to that same address |
| Local key | The complete key for the same unit, unchanged |
| Protocol version | Leave at `auto` |
| Poll only | Leave off initially |

Confirm the detected **Device profile** and enter a **Name**. On the device
page, verify that the climate entity is available and reports the unit's
actual state. Repeat with each additional unit's own credentials.

- **Unsupported device.** Check LAN discovery, the device ID, local address,
  product ID and required device profile.
- **Connection failed.** Check that the key is current and close competing
  clients. Avoid resetting the unit to troubleshoot.

## What was tested on real hardware

An earlier standalone helper used the OEM account to obtain credentials for
three Green Electric units. Those units run locally. The original process
needed no separate Tuya cloud project, but it depended on an app-specific
client configuration. The [development account wizard](OEM-ONBOARDING.md)
has not completed end-to-end hardware acceptance for a fresh account.

Home Assistant stores the local key in its configuration entry. Protect your
backups. Keep keys, codes, device IDs, API responses, exports and screenshots
containing them private. Leave request body logging off. Control is local.
The appliance may independently contact its manufacturer's cloud.
