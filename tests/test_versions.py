import json
import tomllib
from pathlib import Path

ROOT = Path(__file__).parent.parent


def test_home_assistant_version_is_the_same_everywhere():
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    minimum = json.loads((ROOT / "hacs.json").read_text(encoding="utf-8"))[
        "homeassistant"
    ]
    development = pyproject["dependency-groups"]["dev"]
    assert f"homeassistant=={minimum}" in development
    assert f"pytest-homeassistant[bluetooth]=={minimum}" in development


def test_the_tests_run_on_the_aiodocker_that_home_assistant_installs():
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    manifest = json.loads(
        (ROOT / "custom_components/docker_monitor/manifest.json").read_text(
            encoding="utf-8"
        )
    )
    [requirement] = manifest["requirements"]
    assert requirement.startswith("aiodocker==")
    assert requirement in pyproject["dependency-groups"]["dev"]
