"""Shared dependency, gateway serialization and TinyTuya shutdown regressions."""

import asyncio
import json
import select
import socket
import tomllib
from importlib.metadata import version
from pathlib import Path
from time import time

import pytest
import tinytuya
from packaging.requirements import Requirement
from packaging.version import Version

from custom_components.green_electric.const import DOMAIN
from custom_components.green_electric.device import GreenElectricDevice
from tests.check_tinytuya import compatible_pin, green_requirement, joint_requirement

ROOT = Path(__file__).resolve().parents[1]


def test_shared_tinytuya_requirement():
    """Check the deployed requirement, development metadata and actual install."""
    manifest = json.loads(
        (ROOT / "custom_components/green_electric/manifest.json").read_text()
    )
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    supported = green_requirement()
    assert manifest["domain"] == DOMAIN == "green_electric"
    assert manifest["version"] == project["version"]
    assert version("tinytuya") in supported
    assert "1.22.0" in supported
    assert "1.22.1" in supported
    assert "1.22.42" in supported
    assert "1.21.9" not in supported
    assert "1.23.0" in supported
    assert "1.99.0" in supported
    assert "2.0.0" not in supported


@pytest.mark.parametrize("release", ["1.22.0", "1.22.1", "1.22.42", "1.23.0", "1.99.0"])
def test_accept_shared_pin(release):
    manifest = {
        "domain": "tuya_local",
        "requirements": ["other", f"TinyTuya=={release}"],
    }
    assert compatible_pin(manifest, green_requirement()) == release


@pytest.mark.parametrize(
    "requirements",
    [
        [],
        ["tinytuya==2.0.0"],
        ["tinytuya==1.21.2"],
        ["tinytuya==1.22.*"],
        ["tinytuya~=1.22.0"],
        ["tinytuya==1.22.0", "tinytuya==1.22.1"],
        ["tinytuya==1.22.1; python_version < '3.10'"],
        ["tinytuya @ https://example.invalid/pkg"],
        ["tinytuya==1.22.2rc1"],
    ],
)
def test_reject_conflict_or_unknown_pin(requirements):
    with pytest.raises(ValueError):
        compatible_pin(
            {"domain": "tuya_local", "requirements": requirements}, green_requirement()
        )


@pytest.mark.parametrize(
    ("upstream", "included", "excluded"),
    [
        ("==1.23.0", "1.23.0", "1.23.1"),
        (">=1.22.1,<2", "1.23.0", "1.22.0"),
        ("~=1.22.0", "1.22.1", "1.23.0"),
        ("==1.23.*", "1.23.1", "1.22.1"),
        (">=1.20,!=1.23.1", "1.23.2", "1.23.1"),
    ],
)
def test_joint_requirement(upstream, included, excluded):
    manifest = {"domain": "tuya_local", "requirements": [f"tinytuya{upstream}"]}
    spec = Requirement(joint_requirement(manifest, green_requirement())).specifier
    assert included in spec
    assert excluded not in spec
    assert "1.21.2" not in spec
    assert "2.0.0" not in spec


@pytest.mark.parametrize(
    "spec", ["==2.0.0", "==1.21.2", "===foo", ">=1.23rc1", "==1.22.1+local"]
)
def test_joint_requirement_rejects_bad_inputs(spec):
    with pytest.raises(ValueError):
        joint_requirement(
            {"domain": "tuya_local", "requirements": [f"tinytuya{spec}"]},
            green_requirement(),
        )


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


@pytest.mark.skipif(
    Version(version("tinytuya")) < Version("1.22.1"),
    reason="Idle close detection added in 1.22.1",
)
@pytest.mark.skipif(
    not hasattr(select, "POLLRDHUP"), reason="Requires Linux half-close detection"
)
async def test_gateway_reopens_before_first_write(make_device, mocker):
    """A final unread push followed by FIN must not swallow a child's first write."""
    child = make_device("gateway", "child")
    gateway = child._api.parent
    gateway.set_socketPersistent(True)
    old, stale_peer = socket.socketpair()
    new, peer = socket.socketpair()
    with old, stale_peer, new, peer:
        gateway.socket = old
        stale_peer.sendall(b"stale")
        stale_peer.shutdown(socket.SHUT_WR)
        wire = mocker.Mock(wraps=new)

        def connect(_renew):
            assert child._api_lock.locked()
            assert gateway.socket is None
            assert old.fileno() == -1
            gateway.socket = wire
            return True

        opened = mocker.patch.object(gateway, "_get_socket", side_effect=connect)
        await child.async_set_property("1", True)
        opened.assert_called_once()
        wire.sendall.assert_called_once()
        peer.setblocking(False)
        assert peer.recv(4096) == wire.sendall.call_args.args[0]
        assert child._reported_state == ({}, {})
        assert not child._api_lock.locked()
        gateway.set_socketPersistent(False)


@pytest.mark.skipif(
    Version(version("tinytuya")) < Version("1.22.1"),
    reason="EOF handling added in 1.22.1",
)
async def test_gateway_receive_eof_drops_dead_socket(make_device, mocker):
    """On peer EOF, close once and leave reconnect to the next transaction."""
    child = make_device("gateway", "child")
    gateway = child._api.parent
    gateway.set_socketPersistent(True)
    reader, peer = socket.socketpair()
    with reader, peer:
        reader.settimeout(1)
        gateway.socket = reader
        peer.shutdown(socket.SHUT_WR)
        connect = mocker.patch.object(gateway, "_get_socket", return_value=True)
        async with child._api_lock:
            result = await child._async_socket_job(child._receive_if_ready)
        assert "Err" in result
        connect.assert_called_once()
        assert gateway.socket is None
        assert reader.fileno() == -1
        assert gateway.retry is True
