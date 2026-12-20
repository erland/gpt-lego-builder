#!/usr/bin/env python3
"""Offline use-case policy examples; not a model-building runtime or image judge."""
import copy
from collections import Counter
import unittest


def coverage_complete(pages):
    """Test oracle for unfiltered coverage pagination, never a color inventory."""
    if not pages:
        return False
    first = pages[0]
    offset, count, quantity = 0, 0, 0
    for i, page in enumerate(pages):
        if (page["state"] != "complete" or page["analysis_id"] != first["analysis_id"]
                or page["view"] != "parts" or page["support_filter"] != "all"
                or page["offset"] != offset or page["total_rows"] != first["total_rows"]):
            return False
        count += len(page["rows"])
        quantity += sum(row["quantity"] for row in page["rows"])
        offset = page["next_offset"]
        if offset is None:
            return (i == len(pages)-1 and count == first["total_rows"]
                    and quantity == first["summary"]["quantity"])
        if offset != count:
            return False
    return False


def inventory_ready(rows, resolved, *, approximate_allowed=False, excluded=0, exclusions_accepted=False):
    """Gate on separately evidenced inputs and full resolver response."""
    if not rows or (excluded and not exclusions_accepted):
        return False
    if any(not isinstance(row["quantity"], int) or row["quantity"] <= 0
           or (row["source"] != "element" and
               (type(row.get("color")) is not int or row["color"] in (16, 24)))
           for row in rows):
        return False
    if resolved.get("complete") is not True:
        return False
    if resolved.get("allow_mold_references") and not approximate_allowed:
        return False
    result = resolved.get("color_inventory", [])
    keys = [(row["part_id"], row["color"]) for row in result]
    if all(row["source"] != "element" for row in rows):
        def by_color(entries):
            counts = Counter()
            for row in entries:
                counts[row["color"]] += row["quantity"]
            return counts
        if by_color(rows) != by_color(result):
            return False
    return (len(keys) == len(set(keys)) and
            sum(row["quantity"] for row in result) == sum(row["quantity"] for row in rows))


def step_disposition(expected, actual, *, hard_keys, visual_needed, actual_readable_image, pose_evidence):
    """Expected/actual are labeled mock facts; no image inference performed."""
    for k in hard_keys:
        if k not in actual:
            return "unassessed"
        if expected[k] != actual[k]:
            return "deviation"
    if visual_needed and not (actual_readable_image or pose_evidence):
        return "unassessed"
    return "pass"


PROFILES = {"beginner": 3, "standard": 6, "experienced": 12, "expert": 20}


def part_step_sizes(total, profile="experienced", explicit_cap=None, locked_source=False):
    """Example of segmenting exact ordered poses; not automatic STEP rewriting."""
    # A locked reference step is not resized just to fit a preference.
    cap = min(16, explicit_cap if explicit_cap is not None else (16 if locked_source else PROFILES[profile]))
    if cap < 1:
        raise ValueError("invalid step cap")
    return [min(cap, total-i) for i in range(0, total, cap)]


class UseCasePolicyTest(unittest.TestCase):
    def setUp(self):
        # Actual coverage source shape: no reliable color count per set part ID.
        self.rows = [{"source": "rebrickable", "id": "3024", "color": 4, "quantity": 2},
                     {"source": "rebrickable", "id": "3024", "color": 1, "quantity": 1}]
        self.resolved = {"complete": True, "color_inventory": [
            {"part_id": "3024", "color": 4, "quantity": 2},
            {"part_id": "3024", "color": 1, "quantity": 1}]}
        self.coverage = {"state": "complete", "analysis_id": "mock-coverage", "view": "parts",
                         "support_filter": "all", "offset": 0, "total_rows": 2, "next_offset": 1,
                         "summary": {"quantity": 3}}
        self.pages = [{**self.coverage, "rows": [{"source": "rebrickable", "id": "3001", "color": None, "quantity": 2}]},
                      {**self.coverage, "offset": 1, "next_offset": None,
                       "rows": [{"source": "rebrickable", "id": "3024", "color": None, "quantity": 1}]}]
        self.reference = {"part_id": "3024", "color": 4, "quantity": 1, "orientation": "forward",
                          "offset": [0, 0, 20], "source_step": 7, "submodel": "draft-a"}
        self.keys = tuple(self.reference)

    def test_full_coverage_does_not_make_exact_color_inventory(self):
        self.assertTrue(coverage_complete(self.pages))
        self.assertFalse(inventory_ready([r for p in self.pages for r in p["rows"]], self.resolved))

    def test_pagination_requires_last_page_scope_and_total(self):
        self.assertFalse(coverage_complete(self.pages[:1]))
        for changes in ({"offset": 2}, {"analysis_id": "other"}, {"support_filter": "likely_supported"},
                        {"total_rows": 3}, {"rows": [{"quantity": 2}]}):
            self.assertFalse(coverage_complete([self.pages[0], {**self.pages[1], **changes}]))

    def test_verified_color_inventory(self):
        self.assertTrue(inventory_ready(self.rows, self.resolved))
        self.assertFalse(inventory_ready(self.rows, {**self.resolved, "complete": False}))
        self.assertFalse(inventory_ready(self.rows, {**self.resolved, "color_inventory": self.resolved["color_inventory"][:1]}))
        wrong = copy.deepcopy(self.resolved)
        wrong["color_inventory"][0]["color"] = 2
        self.assertFalse(inventory_ready(self.rows, wrong))
        altered = copy.deepcopy(self.rows)
        altered[0]["color"] = 16
        self.assertFalse(inventory_ready(altered, self.resolved))

    def test_exclusion_and_approximation_not_implicit(self):
        self.assertFalse(inventory_ready(self.rows, self.resolved, excluded=2))
        self.assertTrue(inventory_ready(self.rows, self.resolved, excluded=2, exclusions_accepted=True))
        proxy = {**self.resolved, "allow_mold_references": True}
        self.assertFalse(inventory_ready(self.rows, proxy))
        self.assertTrue(inventory_ready(self.rows, proxy, approximate_allowed=True))

    def test_reference_mismatch_not_fixed_by_mechanical_success(self):
        for changed in ({"orientation": "back"}, {"offset": [0, 0, 0]}, {"color": 1},
                        {"part_id": "3023"}, {"source_step": 8}, {"submodel": "wrong"}):
            self.assertEqual(step_disposition(self.reference, {**self.reference, **changed}, hard_keys=self.keys,
                visual_needed=True, actual_readable_image=True, pose_evidence=True), "deviation")

    def test_visual_evidence_required_only_when_needed(self):
        args = {"hard_keys": self.keys, "visual_needed": True}
        self.assertEqual(step_disposition(self.reference, self.reference, **args,
            actual_readable_image=False, pose_evidence=False), "unassessed")
        self.assertEqual(step_disposition(self.reference, self.reference, **args,
            actual_readable_image=True, pose_evidence=False), "pass")
        self.assertEqual(step_disposition(self.reference, self.reference, **args,
            actual_readable_image=False, pose_evidence=True), "pass")
        unknown = {k:v for k,v in self.reference.items() if k != "orientation"}
        self.assertEqual(step_disposition(self.reference, unknown, **args,
            actual_readable_image=True, pose_evidence=False), "unassessed")

    def test_free_design_hard_constraints_not_flexible_preferences(self):
        design = {"width_studs": 8, "colour": "blue", "trim": "black"}
        alternate = {**design, "trim": "gray"}
        args = {"hard_keys": ("width_studs","colour"), "visual_needed": False,
                "actual_readable_image": False, "pose_evidence": True}
        self.assertEqual(step_disposition(design, alternate, **args), "pass")
        self.assertEqual(step_disposition(design, {**alternate, "width_studs": 9}, **args), "deviation")

    def test_profile_and_locked_order(self):
        self.assertEqual(part_step_sizes(8, "beginner"), [3,3,2])
        self.assertEqual(part_step_sizes(20, "expert"), [16,4])
        self.assertEqual(part_step_sizes(9, "experienced", explicit_cap=4), [4,4,1])
        self.assertEqual(part_step_sizes(8, "beginner", locked_source=True), [8])
        self.assertEqual(part_step_sizes(18, "beginner", locked_source=True), [16,2])
        # Each reference step is handled independently; never merge across boundaries.
        self.assertEqual([part_step_sizes(n, locked_source=True) for n in (2,3)], [[2],[3]])


if __name__ == "__main__":
    unittest.main(verbosity=2)
