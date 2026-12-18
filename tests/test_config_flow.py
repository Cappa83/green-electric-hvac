"""Tests for the Green Electric configuration flow."""

import logging
from unittest.mock import AsyncMock, call

import pytest
import voluptuous as vol
from homeassistant.components.logger.helpers import get_integration_loggers
from homeassistant.const import CONF_HOST, CONF_NAME
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import ConfigEntryNotReady
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.green_electric import (
    async_setup_entry,
    async_unload_entry,
    async_update_entry,
    config_flow,
)
from custom_components.green_electric.const import (
    CONF_COUNTRY_CODE,
    CONF_DEVICE_ID,
    CONF_EMAIL,
    CONF_LOCAL_KEY,
    CONF_OTP,
    CONF_POLL_ONLY,
    CONF_PROTOCOL_VERSION,
    CONF_TYPE,
    DOMAIN,
    GREEN_ELECTRIC_PRODUCT_ID,
)
from custom_components.green_electric.green_electric_provisioner import (
    ExpiredChallenge,
    InvalidOtp,
    RateLimited,
    ServiceUnavailable,
)

TEST_KEY = ")<jO<@)'P1|kR$Kd"
PRODUCT_ID = "hw50w7qvxluhslkk"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Enable loading the custom integration."""
    yield


@pytest.fixture
def bypass_setup(mocker):
    """Prevent runtime setup after a config entry is created."""
    mocker.patch(
        "custom_components.green_electric.async_setup_entry", return_value=True
    )


@pytest.fixture(autouse=True)
def bypass_discovery(mocker):
    """Avoid opening the background LAN rediscovery loop in flow tests."""
    mocker.patch(
        "custom_components.green_electric.async_start_discovery", new=AsyncMock()
    )


def setup_device_mock(mock, mocker):
    """Configure a device mock that matches only the Green Electric profile."""
    mock_type = mocker.MagicMock()
    mock_type.legacy_type = "green_electric_hvac"
    mock_type.config_type = "green_electric_hvac"
    mock_type.match_quality.return_value = 101
    mock_type.product_display_entries.return_value = [(None, None)]
    mock.async_possible_types = AsyncMock(return_value=[mock_type])


def provisioned_devices():
    """Return one normalized Green Electric device without real credentials."""
    return {
        "green-device-1": {
            "category": "kt",
            "id": "green-device-1",
            "ip": "",
            CONF_LOCAL_KEY: "test-local-key",
            "name": "Bedroom AC",
            "node_id": "",
            "online": True,
            "product_id": PRODUCT_ID,
            "product_name": "Green Electric AC",
            "uuid": "",
            "support_local": True,
            "direct_local": True,
            "is_hub": False,
            "exists": False,
            "version": None,
        }
    }


async def start_account_flow(hass):
    """Start the user flow and select automatic Green Electric onboarding."""
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(
        flow["flow_id"], user_input={"setup_mode": "green_electric"}
    )
    assert result["step_id"] == "green_electric_account"
    return flow["flow_id"]


@pytest.mark.asyncio
async def test_unconfigured_flow_opens_local_form_directly(hass, mocker):
    """A local-only build must not ask for account information."""
    client = mocker.patch.object(config_flow, "GreenElectricProvisioner")
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "user"}
    )
    assert result["step_id"] == "local"
    assert set(result["data_schema"].schema) == {
        CONF_DEVICE_ID,
        CONF_HOST,
        CONF_LOCAL_KEY,
        CONF_PROTOCOL_VERSION,
        CONF_POLL_ONLY,
    }
    assert_masked_local_key(result)
    client.assert_not_called()


def assert_masked_local_key(form):
    """Check the selector metadata Home Assistant sends to the frontend."""
    selector = form["data_schema"].schema[CONF_LOCAL_KEY]
    assert selector.serialize()["selector"]["text"]["type"] == "password"


@pytest.mark.parametrize("override", [False, True])
async def test_options_keep_masked_local_key(hass, mocker, override):
    """Saving another option retains the effective key and device identity."""
    data = {
        **local_data(),
        CONF_TYPE: "green_electric_hvac",
        CONF_PROTOCOL_VERSION: 3.3,
    }
    options = {CONF_LOCAL_KEY: "synthetic-override"} if override else {}
    entry = MockConfigEntry(
        domain=DOMAIN, data=data, options=options, unique_id="synthetic-hvac"
    )
    entry.add_to_hass(hass)
    original_id = entry.entry_id
    connect = mocker.patch.object(
        config_flow, "async_test_connection", new_callable=AsyncMock
    )
    verify = mocker.patch.object(config_flow, "verified_product_id")
    manager = hass.config_entries.options
    form = await manager.async_init(original_id)
    assert_masked_local_key(form)
    submitted = form["data_schema"]({CONF_POLL_ONLY: True})
    result = await manager.async_configure(form["flow_id"], user_input=submitted)
    assert result["type"] == FlowResultType.CREATE_ENTRY
    expected = options.get(CONF_LOCAL_KEY, data[CONF_LOCAL_KEY])
    assert connect.await_args.args[0][CONF_LOCAL_KEY] == expected
    assert entry.options[CONF_LOCAL_KEY] == expected
    assert entry.options[CONF_POLL_ONLY] is True
    assert entry.data == data
    assert hass.config_entries.async_get_entry(original_id) is entry
    assert entry.unique_id == "synthetic-hvac"
    verify.assert_not_called()


@pytest.mark.asyncio
async def test_user_flow_offers_only_green_electric_and_manual(hass, mocker):
    """The integration must not expose standard Tuya or Smart Life onboarding."""
    mocker.patch.object(
        config_flow, "GREEN_ELECTRIC_PROVISIONER_URL", "https://provisioner.example"
    )
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "user"}
    )
    schema = result["data_schema"]
    assert schema({"setup_mode": "green_electric"})["setup_mode"] == "green_electric"
    assert schema({"setup_mode": "manual"})["setup_mode"] == "manual"
    with pytest.raises(vol.Invalid):
        schema({"setup_mode": "cloud"})


@pytest.mark.asyncio
async def test_manual_mode_opens_advanced_local_form(hass, mocker):
    """Manual setup remains available when an endpoint is configured."""
    mocker.patch.object(
        config_flow, "GREEN_ELECTRIC_PROVISIONER_URL", "https://provisioner.example"
    )
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(
        flow["flow_id"], user_input={"setup_mode": "manual"}
    )
    assert result["step_id"] == "local"


@pytest.mark.asyncio
async def test_unconfigured_provisioner_fails_closed(hass, mocker):
    """Reject account submission if the endpoint is disabled during setup."""
    mocker.patch.object(
        config_flow, "GREEN_ELECTRIC_PROVISIONER_URL", "https://provisioner.example"
    )
    flow_id = await start_account_flow(hass)
    mocker.patch.object(config_flow, "GREEN_ELECTRIC_PROVISIONER_URL", "")
    result = await hass.config_entries.flow.async_configure(
        flow_id,
        user_input={CONF_EMAIL: "person@example.com", CONF_COUNTRY_CODE: "49"},
    )
    assert result["step_id"] == "green_electric_account"
    assert result["errors"] == {"base": "green_electric_not_configured"}


@pytest.mark.asyncio
async def test_account_step_requests_otp(hass, mocker):
    """The account step sends only email and numeric calling code."""
    provisioner = mocker.MagicMock()
    provisioner.async_start = AsyncMock(return_value="challenge-1")
    mocker.patch.object(
        config_flow, "GREEN_ELECTRIC_PROVISIONER_URL", "https://provisioner.example"
    )
    mocker.patch(
        "custom_components.green_electric.config_flow.GreenElectricProvisioner",
        return_value=provisioner,
    )
    flow_id = await start_account_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        flow_id,
        user_input={CONF_EMAIL: " person@example.com ", CONF_COUNTRY_CODE: "49"},
    )
    provisioner.async_start.assert_awaited_once_with("person@example.com", "49")
    assert result["step_id"] == "green_electric_otp"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("error", "flow_error"),
    [
        (RateLimited(), "green_electric_rate_limited"),
        (ServiceUnavailable(), "green_electric_service_unavailable"),
    ],
)
async def test_account_step_errors(hass, mocker, error, flow_error):
    """Provisioning start failures are presented without leaking details."""
    provisioner = mocker.MagicMock()
    provisioner.async_start = AsyncMock(side_effect=error)
    mocker.patch.object(
        config_flow, "GREEN_ELECTRIC_PROVISIONER_URL", "https://provisioner.example"
    )
    mocker.patch(
        "custom_components.green_electric.config_flow.GreenElectricProvisioner",
        return_value=provisioner,
    )
    flow_id = await start_account_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        flow_id,
        user_input={CONF_EMAIL: "person@example.com", CONF_COUNTRY_CODE: "49"},
    )
    assert result["errors"] == {"base": flow_error}


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("error", "step_id", "flow_error"),
    [
        (InvalidOtp(), "green_electric_account", "green_electric_invalid_otp"),
        (
            ExpiredChallenge(),
            "green_electric_account",
            "green_electric_expired_challenge",
        ),
        (RateLimited(), "green_electric_otp", "green_electric_rate_limited"),
        (
            ServiceUnavailable(),
            "green_electric_otp",
            "green_electric_service_unavailable",
        ),
    ],
)
async def test_otp_step_errors(hass, mocker, error, step_id, flow_error):
    """OTP errors stay inside the short-lived setup flow."""
    provisioner = mocker.MagicMock()
    provisioner.async_start = AsyncMock(return_value="challenge-1")
    provisioner.async_complete = AsyncMock(side_effect=error)
    mocker.patch.object(
        config_flow, "GREEN_ELECTRIC_PROVISIONER_URL", "https://provisioner.example"
    )
    mocker.patch(
        "custom_components.green_electric.config_flow.GreenElectricProvisioner",
        return_value=provisioner,
    )
    flow_id = await start_account_flow(hass)
    await hass.config_entries.flow.async_configure(
        flow_id,
        user_input={CONF_EMAIL: "person@example.com", CONF_COUNTRY_CODE: "49"},
    )
    result = await hass.config_entries.flow.async_configure(
        flow_id, user_input={CONF_OTP: "123456"}
    )
    assert result["step_id"] == step_id
    assert result["errors"] == {"base": flow_error}
    if isinstance(error, InvalidOtp):
        provisioner.async_start.return_value = "challenge-2"
        provisioner.async_complete.side_effect = None
        provisioner.async_complete.return_value = provisioned_devices()
        await hass.config_entries.flow.async_configure(
            flow_id,
            user_input={CONF_EMAIL: "person@example.com", CONF_COUNTRY_CODE: "49"},
        )
        result = await hass.config_entries.flow.async_configure(
            flow_id, user_input={CONF_OTP: "654321"}
        )
        assert result["step_id"] == "choose_device"
        assert provisioner.async_complete.await_args_list == [
            call("challenge-1", "123456"),
            call("challenge-2", "654321"),
        ]


@pytest.mark.asyncio
@pytest.mark.parametrize("local_product", [PRODUCT_ID, "foreign"])
async def test_automatic_flow_creates_only_local_entry(
    hass, bypass_setup, mocker, caplog, local_product
):
    """Email, OTP, challenge and cloud session never enter the config entry."""
    email = "private-person@example.com"
    otp = "654321"
    provisioner = mocker.MagicMock()
    provisioner.async_start = AsyncMock(return_value="challenge-secret")
    provisioner.async_complete = AsyncMock(return_value=provisioned_devices())
    mocker.patch.object(
        config_flow, "GREEN_ELECTRIC_PROVISIONER_URL", "https://provisioner.example"
    )
    mocker.patch(
        "custom_components.green_electric.config_flow.GreenElectricProvisioner",
        return_value=provisioner,
    )
    mocker.patch(
        "custom_components.green_electric.config_flow.scan_for_device",
        return_value={
            "ip": "192.0.2.41",
            "version": "3.3",
            "id": "green-device-1",
            "product_id": local_product,
        },
    )
    mock_device = mocker.MagicMock()
    mock_device._protocol_configured = 3.3
    setup_device_mock(mock_device, mocker)
    mocker.patch(
        "custom_components.green_electric.config_flow.async_test_connection",
        return_value=mock_device,
    )

    flow_id = await start_account_flow(hass)
    await hass.config_entries.flow.async_configure(
        flow_id, user_input={CONF_EMAIL: email, CONF_COUNTRY_CODE: "49"}
    )
    result = await hass.config_entries.flow.async_configure(
        flow_id, user_input={CONF_OTP: otp}
    )
    assert result["step_id"] == "choose_device"
    result = await hass.config_entries.flow.async_configure(
        flow_id, user_input={"device_id": "green-device-1"}
    )
    assert result["step_id"] == "search"
    result = await hass.config_entries.flow.async_configure(flow_id, user_input={})
    if local_product != PRODUCT_ID:
        assert result["reason"] == "not_supported"
        return
    assert result["step_id"] == "local"
    result = await hass.config_entries.flow.async_configure(
        flow_id,
        user_input={
            CONF_DEVICE_ID: "green-device-1",
            CONF_HOST: "192.0.2.41",
            CONF_LOCAL_KEY: "test-local-key",
            CONF_PROTOCOL_VERSION: "3.3",
            CONF_POLL_ONLY: False,
        },
    )
    assert result["step_id"] == "select_type"
    result = await hass.config_entries.flow.async_configure(
        flow_id, user_input={CONF_TYPE: "green_electric_hvac||||"}
    )
    assert result["step_id"] == "choose_entities"
    result = await hass.config_entries.flow.async_configure(
        flow_id, user_input={CONF_NAME: "Bedroom AC"}
    )

    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_TYPE] == "green_electric_hvac"
    assert result["data"][CONF_DEVICE_ID] == "green-device-1"
    assert result["data"][CONF_LOCAL_KEY] == "test-local-key"
    for forbidden in {
        CONF_EMAIL,
        CONF_COUNTRY_CODE,
        CONF_OTP,
        "challenge",
        "challenge_id",
        "session",
        "sid",
    }:
        assert forbidden not in result["data"]
    assert email not in caplog.text
    assert otp not in caplog.text
    assert "challenge-secret" not in caplog.text


@pytest.mark.asyncio
async def test_runtime_setup_failure_cleans_cached_device(hass, mocker):
    """Failed setup leaves no stale connection object behind."""
    mock_device = mocker.MagicMock()
    mock_device.async_refresh = AsyncMock(side_effect=RuntimeError("boom"))

    def fake_setup_device(hass, config):
        hass.data.setdefault(DOMAIN, {})
        hass.data[DOMAIN]["deviceid"] = {
            "device": mock_device,
            "tuyadevice": mock_device._api,
        }
        return mock_device

    mocker.patch(
        "custom_components.green_electric.setup_device", side_effect=fake_setup_device
    )
    entry = MockConfigEntry(
        domain=DOMAIN,
        version=1,
        minor_version=1,
        title="Test",
        data={
            CONF_DEVICE_ID: "deviceid",
            CONF_HOST: "192.0.2.10",
            CONF_LOCAL_KEY: TEST_KEY,
            CONF_POLL_ONLY: False,
            CONF_PROTOCOL_VERSION: 3.3,
            CONF_TYPE: "green_electric_hvac",
        },
    )
    with pytest.raises(ConfigEntryNotReady):
        await async_setup_entry(hass, entry)
    assert "deviceid" not in hass.data.get(DOMAIN, {})


@pytest.mark.asyncio
async def test_entry_update_schedules_reload(hass, mocker):
    """Option changes are applied through a normal Home Assistant reload."""
    entry = MockConfigEntry(domain=DOMAIN, data={CONF_DEVICE_ID: "deviceid"})
    schedule_reload = mocker.patch.object(hass.config_entries, "async_schedule_reload")
    await async_update_entry(hass, entry)
    schedule_reload.assert_called_once_with(entry.entry_id)


@pytest.mark.asyncio
async def test_integration_discovery_aborts_for_existing_device(hass):
    """A discovered device already configured in this domain is ignored."""
    entry = MockConfigEntry(domain=DOMAIN, unique_id="bfdiscovered000000")
    entry.add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": "integration_discovery"},
        data={
            CONF_DEVICE_ID: "bfdiscovered000000",
            CONF_HOST: "192.0.2.77",
            "product_id": GREEN_ELECTRIC_PRODUCT_ID,
        },
    )
    assert result["type"] == "abort"
    assert result["reason"] == "already_configured"


@pytest.mark.asyncio
@pytest.mark.parametrize("product_id", ["another-tuya-product", None])
async def test_integration_discovery_rejects_non_green_electric_products(
    hass, product_id
):
    """A foreign or unidentified Tuya device must not enter the setup flow."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": "integration_discovery"},
        data={
            CONF_DEVICE_ID: "bfdiscovered000000",
            CONF_HOST: "192.0.2.77",
            "product_id": product_id,
        },
    )
    assert result["type"] == "abort"
    assert result["reason"] == "not_supported"


def local_data():
    return {
        CONF_DEVICE_ID: "synthetic-hvac",
        CONF_HOST: "192.0.2.41",
        CONF_LOCAL_KEY: "synthetic-local",
        CONF_PROTOCOL_VERSION: "3.3",
        CONF_POLL_ONLY: False,
    }


@pytest.mark.parametrize(
    "change",
    [
        {"product_id": None},
        {"product_id": "foreign"},
        {"id": "other"},
        {"ip": "192.0.2.42"},
        {"ip": None},
    ],
)
async def test_manual_rejects_unverified_device(hass, mocker, change):
    """Matching DP values may not substitute for the LAN identity."""
    mocker.patch.object(
        config_flow,
        "scan_for_device",
        return_value={
            "ip": "192.0.2.41",
            "id": "synthetic-hvac",
            "product_id": PRODUCT_ID,
            **change,
        },
    )
    connect = mocker.patch.object(config_flow, "async_test_connection")
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    configure = hass.config_entries.flow.async_configure
    assert flow["step_id"] == "local"
    result = await configure(flow["flow_id"], user_input=local_data())
    assert result["reason"] == "not_supported"
    connect.assert_not_called()


@pytest.mark.parametrize("source", ["user", "integration_discovery"])
@pytest.mark.parametrize("complete", [True, False])
async def test_local_setup_checks_real_profile(
    hass, mocker, bypass_setup, source, complete
):
    """Drive the flow through actual TinyTuya status parsing and the shipped YAML."""
    discovery = {
        CONF_DEVICE_ID: "synthetic-hvac",
        CONF_HOST: "192.0.2.41",
        "product_id": PRODUCT_ID,
    }
    scan = mocker.patch.object(
        config_flow.tinytuya,
        "find_device",
        return_value={
            "ip": "192.0.2.41",
            "id": "synthetic-hvac",
            "product_id": PRODUCT_ID,
        },
    )
    api = mocker.patch.object(config_flow.tinytuya, "Device").return_value
    api.parent = None
    dps = {
        "1": True,
        "2": 210,
        "3": 20,
        "4": "hot",
        "5": "auto",
        "18": 50,
        "20": 0,
        "105": "off",
        "110": 0,
        "113": "0",
        "114": "0",
        "123": "0",
        "126": "0",
        "127": "0",
        "131": False,
        "132": False,
    }
    if not complete:
        del dps["2"]
    api.status.return_value = {"dps": dps}
    flow = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": source}, data=discovery if source != "user" else None
    )
    configure = hass.config_entries.flow.async_configure
    assert flow["step_id"] == "local"
    result = await configure(flow["flow_id"], user_input=local_data())
    assert scan.call_count == int(source == "user")
    if not complete:
        assert result["reason"] == "not_supported"
        return
    assert result["step_id"] == "select_type"
    await configure(flow["flow_id"], user_input=result["data_schema"]({}))
    result = await configure(flow["flow_id"], user_input={CONF_NAME: "AC"})
    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_TYPE] == "green_electric_hvac"


async def test_existing_entry_lifecycle_keeps_identifiers_private(hass, mocker, caplog):
    """Existing entries without a product field still start and reload without a scan."""
    data = {
        **local_data(),
        CONF_PROTOCOL_VERSION: 3.3,
        CONF_TYPE: "green_electric_hvac",
    }
    entry = MockConfigEntry(domain=DOMAIN, title="Climate", data=data)
    api = mocker.patch.object(config_flow.tinytuya, "Device").return_value
    api.parent = None
    api.status.return_value = {"dps": {"1": True}, "devId": data[CONF_DEVICE_ID]}
    scan = mocker.patch.object(config_flow.tinytuya, "find_device")
    mocker.patch.object(hass.config_entries, "async_forward_entry_setups")
    mocker.patch.object(hass.config_entries, "async_schedule_reload")
    with caplog.at_level(logging.DEBUG, logger="custom_components.green_electric"):
        for _ in range(2):
            assert await async_setup_entry(hass, entry)
            await async_update_entry(hass, entry)
            assert await async_unload_entry(hass, entry)
    scan.assert_not_called()
    for key in (CONF_DEVICE_ID, CONF_LOCAL_KEY, CONF_HOST):
        assert data[key] not in caplog.text


async def test_debug_logging_excludes_raw_transport(hass):
    """Home Assistant must not enable verbose TinyTuya discovery/packet logs."""
    loggers = await get_integration_loggers(hass, DOMAIN)
    assert "custom_components.green_electric" in loggers
    assert "tinytuya" not in loggers
