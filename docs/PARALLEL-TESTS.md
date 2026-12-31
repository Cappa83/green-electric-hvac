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
| [Tuya Local, updated 2026.12.1 manifest](https://github.com/make-all/tuya-local/blob/860a8ed6f815b0de9d41691359b38638af0c3324/custom_components/tuya_local/manifest.json) | `==1.22.1` |
| [Tuya Local, 2027.1.0 manifest](https://github.com/make-all/tuya-local/blob/71e502303e324dfddacaabc75a85824da60d9df7/custom_components/tuya_local/manifest.json) | `==1.22.1` |
| Green Electric 0.1.2 | `==1.22.0` |
| Green Electric 0.1.3 | `~=1.22.0` |
| Green Electric 0.1.4 | `>=1.22.0,<2` |

Both integrations declare `local_push`. Neither requires the other. The
manifest can change without a version bump. Check the actual installed
manifest. Green Electric permits stable 1.x releases starting with 1.22.0.
A shared version must satisfy both applications. The range alone neither
forces an upgrade nor proves compatibility with a future release. Restart
HA after package changes and verify the loaded version. Review TinyTuya
2.x separately before changing the upper bound.

[TinyTuya 1.22.1](https://github.com/jasonacox/tinytuya/compare/v1.22.0...v1.22.1)
checks for a closed persistent connection before sending, including
`nowait=True` writes. Linux can detect a half-close behind unread data
with `POLLRDHUP`. The fallback peek on other platforms can miss it. TinyTuya
discards old buffered data on replacement. EOF now closes the dead socket
and follows the bounded retry path. A receive interrupted by shutdown must
still exit without reconnecting. TinyTuya's Monitor fixes affect its own
reconnect queue. Green Electric uses its own receive loop.

Green Electric serializes initial refresh, reads and writes with the same
gateway lock, drains cancelled workers and restores the parent's retry flag.
Only native reports confirm pending changes. Version 1.22.0 remains usable
for older pins but lacks the two connection fixes tested here.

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

The TinyTuya workflow runs daily at 05:17 UTC, on pushes, pull requests
and manual runs. Four jobs check the minimum, the latest stable Tuya Local
release, Tuya Local main and the latest supported TinyTuya. The two
upstream checks read manifest data only. For each, uv resolves the latest
stable release satisfying both sets of constraints before installing the
selected version into the test environment. Empty intersections, unsupported
metadata, failed downloads and regression failures surface separately by job.
Check failures before updating. For a confirmed regression, exclude the
affected release or fix the problem and add a regression test.

The normal suite covers dependency parity, both gateway construction orders,
blocked refresh and write, a monitor starting during setup, and shutdown of a
partial frame on a local socket pair. On 1.22.1 and later it also checks
peer EOF and the first child write after an idle close with unread data
(on Linux). The shutdown timing check targets Linux.
The development-only Bluetooth dependency matches the Home Assistant 2026.8.2
test harness. It is absent from the integration manifest.

For the optional two-integration test, use a separate checkout and its Home
Assistant 2026.12.x test environment. Run each load order in a fresh interpreter.
Use a separate environment for each pin. Run in a fresh temporary workspace
with Git and uv available. The 2026.12.0 checkout needs the HA test harness's
Bluetooth constraint (7.2.1) to keep the recover_adapter fixture available.

```bash
set -e
ge="$PWD"
work="$(mktemp -d)"
git clone https://github.com/make-all/tuya-local.git "$work/tuya"
for ref in 49439103bc465f6b99dd70203b4863e10f295c22 \
           3e65b6a57c7936080ee4f64e4236fd7b69e8ca1e \
           860a8ed6f815b0de9d41691359b38638af0c3324 \
           71e502303e324dfddacaabc75a85824da60d9df7; do
  tree="$work/$ref"
  git -C "$work/tuya" worktree add --detach "$tree" "$ref"
  pin="$(uv run --no-project --python 3.14 --with packaging python tests/check_tinytuya.py \
    "$tree/custom_components/tuya_local/manifest.json")"
  (cd "$tree" && uv sync --python 3.14 -P "tinytuya==$pin" -P habluetooth==7.2.1)
  for first in green_electric tuya_local; do
    PYTHONPATH="$ge:$tree" "$tree/.venv/bin/python" -m pytest \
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
- [ ] Test a fresh installation in both orders and an upgrade from v0.1.2.
  Fully restart HA. Verify both domains load, TinyTuya matches the pin, entities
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
  and a full restart. Reverting only Green Electric to v0.1.2 brings back the
  pin conflict if Tuya Local requires 1.22.1.
- [ ] Run HACS validation against the intended repository revision before
  release. Recheck the Tuya Local manifest if its final release differs.
