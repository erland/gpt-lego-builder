#!/usr/bin/env python3
"""DEV-017B offline contract examples, not an executing assistant or engine.

Representative envelopes mirror upstream response semantics; no fixture poses
are asserted mechanically valid. Exercise orchestration gates on mock data.
"""
import copy
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = json.loads((ROOT / "docs/mcp-v2/construction-tools.json").read_text())


def commit_allowed(route, expected_revision, observed_revision, request, evidence):
    """Test oracle only: a commit may be attempted, not proof it will succeed."""
    if expected_revision != observed_revision or evidence.get("revision") != expected_revision:
        return False
    if route == "exact_step":
        return (
            evidence.get("valid") is True
            and evidence.get("applied") is False
            and request == evidence.get("request_parts")
            and 1 <= len(request) <= CONTRACT["limits"]["exact_step_parts"]
        )
    raise ValueError(route)


def classify_commit(expected_revision, expected_parts, response):
    requested_refs = [row["ref"] for row in expected_parts]
    if not isinstance(response, dict):
        return "inspect_before_retry"
    if response.get("valid") is False and response.get("applied") is False and response.get("revision") == expected_revision:
        return "repair_without_commit"
    rows = response.get("parts", [])
    ids = [row.get("instance_id") for row in rows] if isinstance(rows, list) and all(isinstance(row, dict) for row in rows) else []
    if (
        response.get("valid") is True and response.get("applied") is True
        and type(response.get("revision")) is int and response["revision"] > expected_revision
        and len(ids) == len(requested_refs) and all(isinstance(i, str) and i for i in ids)
        and len(set(ids)) == len(ids)
        and {row.get("ref") for row in rows} == set(requested_refs)
        and all(all(row.get(field) == wanted.get(field) for field in ("ref", "part_id", "color", "position_ldu", "rotation_ldraw"))
                for row, wanted in zip(rows, expected_parts))
    ):
        return "committed"
    return "inspect_before_retry"


def classify_steps(response):
    """build_step with steps is not atomic: valid=false may still have applied steps."""
    if response["valid"]:
        return "committed" if response["applied"] else "commit_same_steps"
    return "inspect_and_continue_from_state" if response["applied"] else "repair_without_commit"


def search_outcome(response):
    if response["candidates"]:
        return "choose_verified_alternative"
    if response["complete"] is False:
        return CONTRACT["recovery"]["incomplete_empty_search"]
    return CONTRACT["recovery"]["complete_empty_search"]


class ConstructionContract(unittest.TestCase):
    def setUp(self):
        # Illustrative poses only; no geometric claims from this fixture.
        self.parts = [
            {"ref": "base", "part_id": "3020", "color": 7, "position_ldu": [0, 0, 0]},
            {"ref": "top", "part_id": "3024", "color": 4, "position_ldu": [10, -8, 10], "anchor_ref": "base"},
        ]
        # request_parts is test harness metadata, not an engine response field.
        self.proof = {"revision": 0, "valid": True, "applied": False, "request_parts": copy.deepcopy(self.parts)}
        self.expected = [{**row, "rotation_ldraw": [1, 0, 0, 0, 1, 0, 0, 0, 1]} for row in self.parts]
        self.commit = {"revision": 1, "valid": True, "applied": True,
                       "parts": [{**row, "instance_id": f"mock-{i}"} for i, row in enumerate(self.expected)]}

    def test_exact_step_success(self):
        self.assertTrue(commit_allowed("exact_step", 0, 0, self.parts, self.proof))
        self.assertEqual(classify_commit(0, self.expected, self.commit), "committed")
        self.assertEqual(classify_commit(0, self.expected, self.proof), "inspect_before_retry")

    def test_stale_revision(self):
        self.assertFalse(commit_allowed("exact_step", 0, 1, self.parts, self.proof))
        self.assertFalse(commit_allowed("exact_step", 1, 1, self.parts, self.proof))
        self.assertEqual(CONTRACT["recovery"]["stale_revision"], "inspect_and_replan")

    def test_rejected_dry_run(self):
        rejected = {**self.proof, "valid": False, "diagnostic": {"ref": "top", "reason": "collision"}}
        self.assertFalse(commit_allowed("exact_step", 0, 0, self.parts, rejected))
        self.assertEqual(classify_commit(0, self.expected, rejected), "repair_without_commit")

    def test_changed_request_after_dry_run(self):
        changed = copy.deepcopy(self.parts)
        changed[1]["color"] = 1
        self.assertFalse(commit_allowed("exact_step", 0, 0, changed, self.proof))
        self.assertFalse(commit_allowed("exact_step", 0, 0, self.parts[::-1], self.proof))

    def test_partial_steps_are_not_rolled_back(self):
        self.assertEqual(classify_steps({"valid": False, "applied": True}), "inspect_and_continue_from_state")
        self.assertEqual(classify_steps({"valid": False, "applied": False}), "repair_without_commit")
        self.assertEqual(classify_steps({"valid": True, "applied": False}), "commit_same_steps")
        self.assertFalse(CONTRACT["routes"]["multi_step"]["atomic"])

    def test_incomplete_search_is_not_impossible(self):
        self.assertEqual(search_outcome({"complete": False, "candidates": []}), "refine_search")
        self.assertEqual(search_outcome({"complete": True, "candidates": []}), "review_scope_and_requirements")
        self.assertEqual(search_outcome({"complete": False, "candidates": [{"placement_id": "p"}]}), "choose_verified_alternative")

    def test_unknown_or_inconsistent_commit(self):
        self.assertEqual(classify_commit(0, self.expected, None), "inspect_before_retry")
        for bad in [
            {**self.commit, "revision": 0},
            {**self.commit, "parts": self.commit["parts"][:1]},
            {**self.commit, "parts": [{**self.expected[0], "instance_id": "mock-a"}, {**self.expected[1], "instance_id": "mock-a"}]},
            {**self.commit, "parts": [self.commit["parts"][0], {**self.commit["parts"][1], "color": 1}]},
        ]:
            self.assertEqual(classify_commit(0, self.expected, bad), "inspect_before_retry")

    def test_route_contract(self):
        routes = CONTRACT["routes"]
        self.assertEqual(len(routes), 12)
        self.assertEqual(CONTRACT["limits"]["exact_step_parts"], 16)
        self.assertEqual(CONTRACT["limits"]["steps"], 8)
        self.assertEqual(routes["group_transform"]["commit"], "transform_parts")
        self.assertEqual(routes["connector_step"]["payload"], "parts[].on.connector")
        self.assertTrue(routes["connector_step"]["prepare_dry_run"])
        self.assertEqual(routes["submodel_on"]["commit"], "build_step")
        self.assertTrue(routes["submodel_on"]["draft_revision_required"])
        self.assertEqual(routes["unknown_part"]["commit"], "add_part")
        self.assertEqual(routes["symmetric_pair"]["selection"], "candidates[].pair_id")
        self.assertEqual(routes["symmetric_pair"]["commit"], "add_part")
        self.assertTrue(routes["submodel"]["draft_revision_required"])
        self.assertEqual(CONTRACT["identity"]["mounted_group"], "submodel_id")
        for name in ("replace", "transform", "group_transform", "group_detach"):
            self.assertTrue(routes[name]["same_payload"])
            self.assertIs(routes[name]["prepare_dry_run"], True)
            self.assertIs(routes[name]["commit_dry_run"], False)
        self.assertFalse(CONTRACT["runtime_local_code_required"])
        self.assertEqual(CONTRACT["status"], "active_contract_offline_verified_host_pending")


if __name__ == "__main__":
    unittest.main(verbosity=2)
