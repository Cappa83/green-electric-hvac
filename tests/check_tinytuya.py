"""Validate shared TinyTuya requirements before asking uv to select a release."""

import json
import sys
import tomllib
from pathlib import Path

from packaging.requirements import Requirement
from packaging.version import Version

ROOT = Path(__file__).resolve().parents[1]


def tinytuya_requirement(requirements):
    """Reject ambiguous requirements rather than guessing which one HA uses."""
    matches = [
        req for req in map(Requirement, requirements) if req.name.lower() == "tinytuya"
    ]
    if len(matches) != 1:
        raise ValueError("Expected exactly one TinyTuya requirement")
    req = matches[0]
    if req.url or req.marker or req.extras or not req.specifier:
        raise ValueError("Expected an unconditional TinyTuya version requirement")
    return req.specifier


def compatible_pin(manifest, supported):
    """Return only a validated release version suitable for the CI resolver."""
    if manifest["domain"] != "tuya_local":
        raise ValueError("Expected a Tuya Local manifest")
    spec = tinytuya_requirement(manifest["requirements"])
    if len(spec) != 1:
        raise ValueError("Expected an exact Tuya Local pin")
    pin = next(iter(spec))
    if pin.operator != "==" or pin.version.endswith(".*"):
        raise ValueError("Expected an exact Tuya Local pin")
    release = Version(pin.version)
    if release.public != release.base_version or release.local or release.epoch:
        raise ValueError("Expected a stable public TinyTuya release")
    if release not in supported:
        raise ValueError(
            f"Tuya Local pins tinytuya=={release}, outside Green Electric {supported}"
        )
    return str(release)


def green_requirement():
    """Keep package metadata and the HA manifest in sync."""
    manifest = json.loads(
        (ROOT / "custom_components/green_electric/manifest.json").read_text()
    )
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    supported = tinytuya_requirement(manifest["requirements"])
    if supported != tinytuya_requirement(project["dependencies"]):
        raise ValueError("TinyTuya requirements differ in manifest and pyproject")
    return supported


def joint_requirement(manifest, supported):
    """Keep both constraints intact, including future Tuya Local ranges."""
    if manifest["domain"] != "tuya_local":
        raise ValueError("Expected a Tuya Local manifest")
    spec = tinytuya_requirement(manifest["requirements"])
    for part in spec:
        if part.operator == "===":
            raise ValueError("Unsupported arbitrary equality")
        release = Version(part.version.removesuffix(".*"))
        if release.public != release.base_version or release.local or release.epoch:
            raise ValueError("Expected stable public TinyTuya bounds")
    if len(spec) == 1 and str(spec).startswith("==") and "*" not in str(spec):
        compatible_pin(manifest, supported)
    return f"tinytuya{supported & spec}"


if __name__ == "__main__":
    supported = green_requirement()
    if sys.argv[1:] == ["--latest"]:
        print(f"tinytuya{supported}")
    elif sys.argv[1:2] == ["--joint"]:
        print(joint_requirement(json.loads(Path(sys.argv[2]).read_text()), supported))
    else:
        print(compatible_pin(json.loads(Path(sys.argv[1]).read_text()), supported))
