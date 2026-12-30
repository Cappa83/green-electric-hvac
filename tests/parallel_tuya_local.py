"""Opt-in test with a real Tuya Local checkout. See docs/PARALLEL-TESTS.md."""

import asyncio
from importlib import import_module
from importlib.metadata import version

import pytest
import tinytuya
from homeassistant import loader, requirements

from tests.check_tinytuya import tinytuya_requirement


@pytest.mark.usefixtures("enable_custom_integrations")
@pytest.mark.parametrize("first", ["green_electric", "tuya_local"])
async def test_parallel_devices(hass, mocker, first):
    """Load both integrations through HA and send to separate offline transports."""
    modules = {}
    install = mocker.patch(
        "homeassistant.requirements._install_requirements_if_missing",
        side_effect=AssertionError("unexpected dependency install"),
    )
    second = "tuya_local" if first == "green_electric" else "green_electric"
    for domain in (first, second):
        integration = await loader.async_get_integration(hass, domain)
        assert not integration.is_built_in
        assert version("tinytuya") in tinytuya_requirement(integration.requirements)
        await requirements.async_load_installed_versions(
            hass, set(integration.requirements)
        )
        await requirements.async_process_requirements(
            hass, domain, integration.requirements, is_built_in=False
        )
        await integration.async_get_component()
        modules[domain] = import_module(f"custom_components.{domain}.device")
        assert modules[domain].tinytuya is tinytuya
    install.assert_not_called()

    def setup(domain, device_id, host):
        device = modules[domain].setup_device(
            hass,
            {
                "device_id": device_id,
                "name": device_id,
                "host": host,
                "local_key": "0" * 16,
                "protocol_version": 3.3,
                "poll_only": False,
            },
        )
        # Keep real TinyTuya encoding and command dispatch. Replace only the wire.
        device._api.set_socketPersistent(True)
        device._api.socket = mocker.Mock()
        mocker.patch.object(device._api, "_get_socket", return_value=True)
        return device

    green = setup("green_electric", "ac", "192.0.2.1")
    other = setup("tuya_local", "plug", "192.0.2.2")
    assert green._api is not other._api
    assert green._api_lock is not other._api_lock
    green_wire, other_wire = green._api.socket, other._api.socket
    try:
        async with asyncio.timeout(5), asyncio.TaskGroup() as tasks:
            async with green._api_lock:
                tasks.create_task(green.async_set_property("1", True))
                await other.async_set_property("1", False)
                other_wire.sendall.assert_called_once()
                green_wire.sendall.assert_not_called()
        green_wire.sendall.assert_called_once()
        assert green.get_property("1") is True
        assert other.get_property("1") is False
        green.pause()
        green_wire.close.assert_called_once()
        await modules["green_electric"].async_delete_device(hass, {"device_id": "ac"})
        assert "ac" not in hass.data["green_electric"]
        assert hass.data["tuya_local"]["plug"]["device"] is other
        other_wire.close.assert_not_called()
        await other.async_set_property("1", True)
        assert other_wire.sendall.call_count == 2
    finally:
        green._api.set_socketPersistent(False)
        other._api.set_socketPersistent(False)
