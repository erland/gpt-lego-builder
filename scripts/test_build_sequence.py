#!/usr/bin/env python3
"""DEV-013B1/B2: structural coverage and deterministic STEP serialization, not physics."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from ldraw_catalog import build_catalog
from model_validation import load_schema, validate_static_model
from ldraw_export import export_model
from failure_handling import resolve_failure, validate_resolution

ROOT = Path(__file__).resolve().parents[1]
def load(path):
    return json.loads(path.read_text(encoding="utf-8"))

def main():
    schema = load_schema(ROOT)
    catalog = build_catalog(ROOT/"tests/fixtures/ldraw", "fixture", "https://example.invalid/fixture", "fixture")
    legacy = load(ROOT/"examples/studio-compatibility/03-submodels-mpd/model.json")
    def check(model):
        before = copy.deepcopy(model)
        report = validate_static_model(model, schema, catalog, allow_fixture=True)
        assert before == model, "Validator mutated model"
        return report
    baseline = check(legacy)
    assert baseline["result"] == "pass" and baseline["checks"]["build_sequence"] == "not_provided"
    valid = copy.deepcopy(legacy)
    # Reused child definition, two separately placed child instances.
    valid["submodels"][0]["build_steps"] = [["sm002"], ["sm001"]]
    valid["submodels"][1]["build_steps"] = [["p001", "p002"]]
    result = check(valid)
    assert result["result"] == "pass" and result["checks"]["build_sequence"] == "passed", result
    assert result["statistics"]["expanded_parts"] == baseline["statistics"]["expanded_parts"] == 4
    assert result["checks"]["geometry"] == baseline["checks"]["geometry"]

    # Mixed direct parts + submodel instances in the same local step.
    mixed = load(ROOT/"schemas/examples/two-part-submodel.valid.json")
    mixed["submodels"][0]["build_steps"] = [["p1", "s1"]]
    mixed["submodels"][1]["build_steps"] = [["p2"]]
    assert check(mixed)["checks"]["build_sequence"] == "passed"
    assert check(mixed)["result"] == "pass"

    # Single-root sequence (no submodels) and distinct status.
    single = load(ROOT/"schemas/examples/simple-table.valid.json")
    single["submodels"][0]["build_steps"] = [["p001"]]
    assert check(single)["result"] == "pass"
    assert check(single)["checks"]["build_sequence"] == "passed"

    def fail(edit, code, status):
        model = copy.deepcopy(valid)
        edit(model)
        report = check(model)
        assert report["result"] == "fail", report
        assert code in {f["code"] for f in report["findings"]}, report
        assert report["checks"]["build_sequence"] == status, report
        return model, report

    fail(lambda m: m["submodels"][1].pop("build_steps"), "MV230", "failed")
    fail(lambda m: m["submodels"][0].pop("build_steps"), "MV230", "failed")
    fail(lambda m: m["submodels"][0].update(build_steps=[["p001"],["sm001"],["sm002"]]), "MV231", "failed")
    fail(lambda m: m["submodels"][0].update(build_steps=[["missing"],["sm001"],["sm002"]]), "MV231", "failed")
    fail(lambda m: m["submodels"][0].update(build_steps=[["module"],["sm001"],["sm002"]]), "MV231", "failed")
    bad, bad_report = fail(lambda m: m["submodels"][0].update(build_steps=[["sm001"],["sm001"]]), "MV232", "failed")
    fail(lambda m: m["submodels"][0].update(build_steps=[["sm001"]]), "MV233", "failed")
    fail(lambda m: m["submodels"][1].update(build_steps=[["p001"]]), "MV233", "failed")
    for value in ([], [[]], None, ["sm001"], [["sm001","sm001"]], [[1]], [["bad id"]]):
        fail(lambda m: m["submodels"][0].update(build_steps=value), "MV100", "pending")

    resolution = resolve_failure(bad_report, catalog)
    validate_resolution(resolution, load(ROOT/"schemas/failure-resolution.schema.json"))
    assert not resolution["delivery_allowed"] and any("MV232" in a["finding_codes"] for a in resolution["actions"])

    # Independent existing gates remain mandatory even with structurally valid steps.
    invalid_part = copy.deepcopy(valid)
    invalid_part["submodels"][1]["parts"][0]["ldraw_part"] = "987654321.dat"
    report = check(invalid_part)
    assert report["result"] == "fail" and report["checks"]["build_sequence"] == "passed"
    assert "MV310" in {f["code"] for f in report["findings"]}
    duplicate_instance = copy.deepcopy(valid)
    duplicate_instance["submodels"][1]["parts"][0]["instance_id"] = "sm001"
    duplicate_instance["submodels"][1]["build_steps"] = [["sm001","p002"]]
    report = check(duplicate_instance)
    assert report["result"] == "fail" and "MV203" in {f["code"] for f in report["findings"]}

    with tempfile.TemporaryDirectory() as td:
        w = Path(td)
        cp = w/"catalog.json"; cp.write_text(json.dumps(catalog))
        mp = w/"model.json"; out = w/"model.mpd"
        def export(model, expected):
            mp.write_text(json.dumps(model))
            p = subprocess.run([sys.executable, "-B", str(ROOT/"scripts/export_validated_model.py"), str(mp), str(cp), str(out), "--allow-fixture"], capture_output=True, text=True)
            assert p.returncode == expected, p.stdout + p.stderr
            return p
        assert "BLOCKED" in export(bad, 1).stdout and not out.exists()
        for broken in (bad, {**valid, "submodels": [valid["submodels"][0], legacy["submodels"][1]]}):
            try:
                export_model(broken, out)
            except ValueError:
                pass
            else:
                raise AssertionError("Low-level export accepted incomplete sequence")
            assert not out.exists()
        # Disconnected fixture remains a format oracle, never deliverable.
        export(valid, 1)
        assert not out.exists()
        export_model(valid, out)
        data = out.read_bytes()
        assert data.count(b"\n0 STEP\n") == 1
        root_text = data.split(b"0 NOFILE", 1)[0]
        refs = [line for line in root_text.splitlines() if line.startswith(b"1 ")]
        assert refs[0].split()[2] == b"50" and refs[1].split()[2] == b"-50"
        assert b"\n0 STEP\n1 " in root_text
        export_model(valid, out)
        assert out.read_bytes() == data
        # A mixed step preserves explicitly interleaved direct and submodel refs.
        mixed["submodels"][0]["build_steps"] = [["s1", "p1"]]
        export_model(mixed, out)
        refs = [line for line in out.read_text().split("0 NOFILE",1)[0].splitlines() if line.startswith("1 ")]
        assert refs[0].endswith("roof.ldr") and refs[1].endswith("3001.dat")
        # Header text is inert in sequenced exports.
        named = copy.deepcopy(valid)
        named["submodels"][0]["name"] = "FILE invented.ldr\n0 STEP"
        export_model(named, out)
        assert out.read_bytes().count(b"\n0 STEP\n") == 1
        assert b"\n0 FILE invented.ldr\n" not in out.read_bytes()
        export_model(legacy, out)
        expected = (ROOT/"examples/studio-compatibility/03-submodels-mpd/model.mpd").read_bytes()
        assert out.read_bytes() == expected, "Legacy MPD bytes changed"
        original = out.read_bytes()
        export(bad, 1)
        assert out.read_bytes() == original, "Blocked export overwrote existing file"

    print("Build sequence DEV-013B1/B2: PASS (legacy, local coverage, explicit STEP order, repeated submodels, invalid schema/references, independent gates, export refusal)")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
