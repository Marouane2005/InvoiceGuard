"""The compose files must stay valid YAML and only reference things that exist in this repository."""
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
FILES = ["docker-compose.yml", "docker-compose.prod.yml"]


def _load(name):
    return yaml.safe_load((ROOT / name).read_text())


def test_compose_files_parse_and_every_service_has_an_image_source():
    for name in FILES:
        services = _load(name)["services"]
        assert services, name
        for key, svc in services.items():
            assert "build" in svc or "image" in svc, f"{name}: {key} has neither build nor image"


def test_mounted_files_and_build_context_exist():
    for name in FILES:
        for key, svc in _load(name)["services"].items():
            if svc.get("build") == ".":
                assert (ROOT / "Dockerfile").is_file()
            for volume in svc.get("volumes", []):
                source = str(volume).split(":")[0]
                if source.startswith("./") and not source.startswith("./backups"):
                    assert (ROOT / source).exists(), f"{name}: {key} mounts missing {source}"


def test_depends_on_names_real_services():
    for name in FILES:
        services = _load(name)["services"]
        for key, svc in services.items():
            deps = svc.get("depends_on", [])
            for dep in deps if isinstance(deps, (list, dict)) else []:
                assert dep in services, f"{name}: {key} depends on unknown service {dep}"


def test_variables_used_in_compose_are_documented_in_env_example():
    documented = set(re.findall(r"^#?\s*([A-Z][A-Z0-9_]+)=", (ROOT / ".env.example").read_text(), re.M))
    for name in FILES:
        used = set(re.findall(r"\$\{([A-Z][A-Z0-9_]+)", (ROOT / name).read_text()))
        assert used <= documented, f"{name} uses undocumented variables: {sorted(used - documented)}"
