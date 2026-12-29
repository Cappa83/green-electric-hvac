# Running Green Electric HVAC alongside Tuya Local

Use **different appliances**. Do not share a gateway or open two local sessions
to the same unit across integrations. Each domain owns its device cache,
connections and locks. Sharing the installed Python package does not coordinate
two clients on one socket.

## Compatibility baseline

| Source | TinyTuya requirement |
| --- | --- |
| [Green Electric v0.1.1](https://github.com/Cappa83/green-electric-hvac/blob/v0.1.1/custom_components/green_electric/manifest.json) | `==1.21.2` |
| [Tuya Local 2026.12.0](https://github.com/make-all/tuya-local/blob/49439103bc465f6b99dd70203b4863e10f295c22/custom_components/tuya_local/manifest.json) | `==1.22.0` |
| [Tuya Local main, manifest 2026.12.1](https://github.com/make-all/tuya-local/blob/3e65b6a57c7936080ee4f64e4236fd7b69e8ca1e/custom_components/tuya_local/manifest.json) | `==1.22.0` |
| Green Electric 0.1.2 candidate, manifest and project metadata | `==1.22.0` |

Both integrations declare `local_push`. Neither requires the other. The
Home Assistant installer reads the exact manifest pins, even though the
Tuya Local development project allows `tinytuya~=1.22.0`.

[TinyTuya 1.22.0](https://github.com/jasonacox/tinytuya/releases/tag/v1.22.0)
shuts down the socket before closing it. An interrupted receive-only operation
can return `None` without reconnecting. This does not serialize writes, retries
or status calls. Green Electric still drains cancelled socket workers, checks
readability, restores the gateway retry flag and confirms pending values from
native reports. Initial refresh now takes the same lock as the receiver and
writer and checks again whether monitoring has started. The optional
`preserve_spaces` setting stays at its default. Wizard and IR/RF changes do
not affect this profile. See the [upstream diff](https://github.com/jasonacox/tinytuya/compare/v1.21.2...v1.22.0).

## Automated checks

Run from the Green Electric repository with Python 3.14 and libturbojpeg.

```bash
uv run pytest --cov=custom_components/green_electric
(cd provisioner && uv run --extra api --extra test pytest)
uv run ruff check .
uv run ruff check --select I .
uv run ruff format --check .
uv run yamllint custom_components/green_electric/devices
uv run untranslated_entities
```

The normal suite covers dependency parity, both gateway construction orders,
blocked refresh and write, a monitor starting during setup, and shutdown of a
partial frame on a local socket pair. The shutdown timing check targets Linux.
The development-only Bluetooth dependency matches the Home Assistant 2026.8.2
test harness. It is absent from the integration manifest.

For the optional two-integration test, use a separate checkout and its Home
Assistant 2026.12.3 test environment. Run each load order in a fresh interpreter.
The last loop switches only the Tuya Local source, retaining the same test
environment. Run this in a fresh temporary workspace with Git and uv available.

```bash
set -e
ge="$PWD"
work="$(mktemp -d)"
git clone https://github.com/make-all/tuya-local.git "$work/tuya"
git -C "$work/tuya" switch --detach 3e65b6a57c7936080ee4f64e4236fd7b69e8ca1e
git -C "$work/tuya" worktree add --detach "$work/release" 49439103bc465f6b99dd70203b4863e10f295c22
(cd "$work/tuya" && uv sync --python 3.14)
for tree in tuya release; do
  for first in green_electric tuya_local; do
    PYTHONPATH="$ge:$work/$tree" "$work/tuya/.venv/bin/python" -m pytest \
      -p no:respx -o asyncio_default_fixture_loop_scope=function \
      "tests/parallel_tuya_local.py::test_parallel_devices[$first]"
  done
done
```

The test loads both components through Home Assistant, rejects package
installation, exercises independent commands using real TinyTuya encoding
and simulated transports, then pauses and removes the Green Electric device.
The other device must still accept a command. No physical ACK, full config
entry lifecycle or LAN discovery is inferred from this test.

## Hardware acceptance before release

Record HA, both integration versions or commits, TinyTuya, firmware, protocol,
test time and actual outcomes. Keep credentials and device identifiers private.

- [ ] Back up a test instance. Record entity IDs and starting states. Use a
  supported Green Electric unit (`hw50w7qvxluhslkk`) and a different Tuya Local
  appliance. Close other clients and suspend competing test automations.
- [ ] Test a fresh installation in both orders and an upgrade from v0.1.1.
  Fully restart HA. Verify both domains load, TinyTuya reports 1.22.0, entities
  retain their IDs and logs show no dependency reinstall or retry loop.
- [ ] Test automatic discovery, validated setup, local push and poll-only mode.
  Change fan speed and target temperature while operating the other appliance.
  Check physical feedback and native reports after the five-second optimistic
  window. Check a remote-control change reaches HA. No stale state, cross-talk
  or duplicate command should remain.
- [ ] Where a supported shared gateway is available, repeat with two children
  in one domain. Reload one during activity on the other. Check status and
  write serialization, correct child routing and recovery of both devices.
  Record unavailable topologies as untested.
- [ ] Interrupt only the AC network path, then restore it. Check reconnection,
  fresh state and continued Tuya Local operation. Reload each entry separately.
  Restart HA while idle and during updates. Look for stuck workers, repeated
  reconnects, orphaned tasks and duplicate entities.
- [ ] Restore original settings. Verify rollback using the pre-test backup
  and a full restart. Reverting only Green Electric to v0.1.1 brings back the
  pin conflict if Tuya Local still requires 1.22.0.
- [ ] Run HACS validation against the intended repository revision before
  release. Recheck the Tuya Local manifest if its final release differs.
