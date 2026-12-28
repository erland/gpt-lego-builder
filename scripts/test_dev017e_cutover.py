"""Inspect actual built ZIPs: six canonical peers, external MCP only, no legacy runtime."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile
import yaml

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("--version", required=True)
args = parser.parse_args()
cfg = yaml.safe_load((root / "gpt-project.yaml").read_text())
core = (root / cfg["instructions"]["core"]).read_text().strip()
behaviors = {skill["id"]: (root / skill["source"]).read_text().strip() for skill in cfg["skills"]["definitions"]}
assert set(behaviors) == {"lego-model-building", "lego-model-delivery"}
registry = yaml.safe_load((root / "runtime-distribution-registry.yaml").read_text())
entrypoints = {
    "chat": ("assistant/instructions.md", "assistant/runtime-contract.json"),
    "claude_project": ("project/instructions.md", "project/runtime-contract.json"),
    "claude_skills": ("skills/lego-model-building/SKILL.md", "runtime-contract.json"),
    "claude_plugin": ("skills/lego-model-building/SKILL.md", "runtime-contract.json"),
    "plugin": ("skills/lego-model-building/SKILL.md", "runtime-contract.json"),
    "opencode": ("AGENTS.md", ".opencode/runtime-contract.json"),
}
assert set(entrypoints) == set(registry["active_targets"])
for target, (instruction, contract) in entrypoints.items():
    path = root / "dist" / registry["targets"][target]["artifact_pattern"].format(version=args.version)
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        assert z.testzip() is None
        text = z.read(instruction).decode()
        # Multi-skill packages keep each behaviour in its own Skill; the other targets carry all of them.
        if instruction.startswith("skills/"):
            prefix = "skills/"
            for ident, behavior in behaviors.items():
                skill = z.read(f"{prefix}{ident}/SKILL.md").decode()
                assert core in skill and behavior in skill, (target, ident)
                assert all(other not in skill for name, other in behaviors.items() if name != ident), (target, ident)
        elif target == "opencode":
            assert core in text, target
        else:
            assert core in text and all(behavior in text for behavior in behaviors.values()), target
        assert not any(n.endswith((".py", ".ts", ".zip", ".pyc")) or
                       "lego-runtime/" in n or "verified-stud-profiles" in n or
                       n.endswith("catalog.json") for n in names), target
        snapshot = json.loads(z.read(contract))
        assert snapshot["runtime_id"] == registry["targets"][target]["runtime_id"]
        requirements = snapshot["capabilities"]["requirements"]
        assert requirements["external_tools"]["level"] == "required"
        assert requirements["external_tools"]["preferred_protocols"] == ["mcp"]
        assert requirements["code_execution"]["level"] == "not_required"
        assert all(v != "required" for v in requirements["filesystem"].values())
        assert snapshot["tools"]["tools"] == cfg["tools"]["tools"]
        assert snapshot["workspace_state"]["workspace"]["requirement"] == "optional"
        assert set(snapshot["artifacts"]["outputs"]) == {"model", "checkpoint", "render", "instructions"}
        if target != "claude_project":
            schemas = [n for n in names if n.endswith("/portable-checkpoint.schema.json")]
            assert schemas and all(z.read(n) == (root / "schemas/mcp/portable-checkpoint.schema.json").read_bytes() for n in schemas)
        if target == "claude_plugin":
            assert ".claude-plugin/plugin.json" in names and "plugin.json" not in names
            # 1.7.1 adds a generated start router to multi-skill plugins.
            assert {n for n in names if n.startswith("skills/") and n.endswith("/SKILL.md")} == {
                "skills/start/SKILL.md", *(f"skills/{ident}/SKILL.md" for ident in behaviors)}
        if target == "plugin":
            assert "plugin.json" in names and ".claude-plugin/plugin.json" not in names
        if target == "opencode":
            for ident, behavior in behaviors.items():
                assert behavior in z.read(f".opencode/skills/{ident}/SKILL.md").decode()
        print(f"{target}: canonical MCP-only package PASS")

project_path = root / "dist" / registry["project_artifact"]["artifact_pattern"].format(version=args.version)
with zipfile.ZipFile(project_path) as z:
    assert z.testzip() is None
    assert "catalog/SHADOW-LICENSE.txt" in z.namelist()
    assert "catalog/SHADOW-NOTICE.md" in z.namelist()
    assert not any(n.startswith("knowledge/lego-runtime/") for n in z.namelist())
    for name, digest in json.loads((root / "docs/mcp-v2/engine-install.json").read_text())["installed_files"].items():
        assert hashlib.sha256(z.read(name)).hexdigest() == digest
assert not any("-engine-" in p.name for p in (root / "dist").glob("*.zip"))
# Test actual release gate behavior with mocked GitHub tag metadata (no publishing).
with tempfile.TemporaryDirectory() as td:
    meta = Path(td) / "release.json"
    meta.write_text(json.dumps({"tagName": "v" + args.version, "isDraft": False}))
    command = [sys.executable, "-B", str(root / "scripts/validate_release_publication.py"),
               "--tag", "v" + args.version, "--metadata", str(meta), "--publish"]
    for publish in ("false", "true"):
        result = subprocess.run(command + [publish], capture_output=True, text=True)
        assert result.returncode == 0, result.stderr
        if yaml.safe_load((root / "project-status.yaml").read_text())["mcp_v2_development"]["verification"]["live_acceptance"] != "pass":
            assert "::warning::Manual MCP host acceptance" in result.stdout
    # Release identity and valid metadata remain blocking.
    for bad in ({"tagName": "v0.0.0", "isDraft": False},
                {"tagName": "v" + args.version, "isDraft": "false"}):
        meta.write_text(json.dumps(bad))
        assert subprocess.run(command + ["true"], capture_output=True).returncode != 0
print("Project archive, pin, license retention and release metadata/advisory policy: PASS")
