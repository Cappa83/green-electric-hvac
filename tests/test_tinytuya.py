"""Shared dependency, gateway serialization and TinyTuya shutdown regressions."""

import asyncio
import json
import socket
import tomllib
from importlib.metadata import version
from pathlib import Path
from time import time

import pytest
import tinytuya

from custom_components.green_electric.const import DOMAIN
from custom_components.green_electric.device import GreenElectricDevice

ROOT = Path(__file__).resolve().parents[1]


def test_shared_tinytuya_requirement():
    """Tuya Local 2026.12.0 and 2026.12.1 both require this exact version."""
    manifest = json.loads(
        (ROOT / "custom_components/green_electric/manifest.json").read_text()
    )
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    expected = "tinytuya==1.22.0"
    assert manifest["domain"] == DOMAIN == "green_electric"
    assert manifest["version"] == project["version"]
    assert expected in manifest["requirements"]
    assert expected in project["dependencies"]
    assert f"tinytuya=={version('tinytuya')}" == expected


@pytest.fixture
def make_device(hass):
    """Use actual TinyTuya objects with synthetic IDs and no discovery."""
    hass.data[DOMAIN] = {}

    def create(gateway, child=None):
        return GreenElectricDevice(
            child or gateway, gateway, "192.0.2.1", "0" * 16, 3.3, child, hass
        )

    return create


@pytest.mark.parametrize("parent_first", [True, False])
async def test_gateway_serializes_refresh_and_write(make_device, mocker, parent_first):
    """Initial status and queued writes must both respect the gateway lock."""
    if parent_first:
        parent = make_device("gateway")
    reader = make_device("gateway", "reader")
    if not parent_first:
        parent = make_device("gateway")
    writer = make_device("gateway", "writer")
    assert reader._api.parent is writer._api.parent is parent._api
    assert reader._api_lock is writer._api_lock is parent._api_lock
    assert make_device("other")._api_lock is not parent._api_lock
    status = mocker.patch.object(
        reader._api, "status", return_value={"dps": {"1": True}}
    )
    send = mocker.patch.object(writer._api, "set_multiple_values", return_value=None)
    writer._add_properties_to_pending_updates({"1": False})
    submit = mocker.spy(reader._hass, "async_add_executor_job")

    async with asyncio.timeout(5), asyncio.TaskGroup() as tasks:
        async with parent._api_lock:
            tasks.create_task(reader.async_refresh())
            tasks.create_task(writer._send_pending_updates())
            await asyncio.sleep(0)
            submit.assert_not_called()
    status.assert_called_once_with()
    send.assert_called_once_with({"1": False}, nowait=True)
    assert reader.get_property("1") is True
    assert writer.get_property("1") is False
    assert writer._reported_state == ({}, {})
    assert not parent._api_lock.locked()


async def test_refresh_skips_if_monitor_started_while_waiting(make_device, mocker):
    device = make_device("gateway", "child")
    status = mocker.patch.object(device._api, "status", return_value={})
    async with asyncio.timeout(5), asyncio.TaskGroup() as tasks:
        async with device._api_lock:
            tasks.create_task(device.async_refresh())
            await asyncio.sleep(0)
            device._running = True
    status.assert_not_called()
    assert not device._api_lock.locked()


async def test_shutdown_interrupts_partial_frame_without_reconnect(make_device, mocker):
    """Exercise real receive(), shutdown and retry restoration on a local socket."""
    device = make_device("gateway", "child")
    transport = device._api.parent
    assert isinstance(transport, tinytuya.Device)
    loop = asyncio.get_running_loop()
    blocked = asyncio.Event()
    reader, peer = socket.socketpair()
    with reader, peer:
        reader.settimeout(4)
        transport.socket = mocker.Mock(wraps=reader)
        # Keep the test offline even if a future regression attempts a reconnect.
        connect = mocker.patch.object(transport, "_get_socket", return_value=True)

        # One byte makes the selector readable but cannot complete a frame.
        # Signal on the next read, while the worker still owns the gateway.
        recv_mock = transport.socket.recv

        def recv(size):
            if recv_mock.call_count == 2:
                loop.call_soon_threadsafe(blocked.set)
            return reader.recv(size)

        recv_mock.side_effect = recv
        peer.sendall(b"\x00")
        device._last_full_poll = time()
        device._cached_state = {"1": True, "updated_at": device._last_full_poll}
        device._running = True
        device._refresh_task = asyncio.create_task(device.receive_loop())
        try:
            async with asyncio.timeout(2):
                await blocked.wait()
                assert transport.retry is False
                assert device._api_lock.locked()
                await device.async_stop()
        finally:
            peer.close()
            if device._refresh_task and not device._refresh_task.done():
                await device.async_stop()
        connect.assert_called_once()
        assert transport.socket is None
        assert transport.retry is True
        assert not device._api_lock.locked()
        assert device._refresh_task is None
