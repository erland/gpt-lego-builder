"""Active MCP release/CI checks; historical study workflows are opt-in only."""
from pathlib import Path
import yaml

root = Path(__file__).resolve().parents[1]
def read(name):
    return yaml.load((root / ".github/workflows" / name).read_text(), Loader=yaml.BaseLoader)
ci, release = read("ci.yml"), read("release.yml")
assert set(ci["on"]) == {"push", "pull_request", "workflow_dispatch", "workflow_call"}
assert ci["on"]["push"]["branches"] == ["main"]
assert ci["concurrency"]["cancel-in-progress"] == "true"
assert set(release["on"]) == {"release", "workflow_dispatch"}
assert release["on"]["workflow_dispatch"]["inputs"]["publish"]["default"] == "false"
for flow, job in ((ci, "validate"), (release, "build")):
    steps = flow["jobs"][job]["steps"]
    commands = "\n".join(s.get("run", "") for s in steps)
    required = ("check_migration_build.py", "build_distributions.py", "validate_distributions.py",
                "validate_generated_delivery.py", "verify_release_artifacts.py", "test_dev017e_cutover.py")
    assert all(commands.count(name) == 1 for name in required)
    assert [commands.index(name) for name in required] == sorted(commands.index(name) for name in required)
    assert all(x not in commands for x in ("build_ldraw_catalog.py", "test_engine_package.py", "test_adaptive_step_acceptance.py"))
    assert any(s.get("uses", "").startswith("actions/upload-artifact@") and
               s["with"]["path"] == "dist/" for s in steps)
commands = "\n".join(s.get("run", "") for s in release["jobs"]["build"]["steps"])
assert commands.index("validate_release_publication.py") < commands.index("gh release upload")
for p in (root / ".github/workflows").glob("*.yml"):
    if p.name not in ("ci.yml", "release.yml"):
        assert set(read(p.name)["on"]) == {"workflow_dispatch"}, p.name
print("MCP CI/release workflow contracts: PASS")
