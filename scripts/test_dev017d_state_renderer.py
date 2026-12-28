#!/usr/bin/env python3
"""Offline policy oracles for the candidate contract, not live MCP execution."""
import copy
import json
from pathlib import Path
import unittest

from jsonschema import Draft202012Validator

SCHEMA = json.loads((Path(__file__).resolve().parents[1] /
                     "schemas/mcp/portable-checkpoint.schema.json").read_text())
HASH = "a" * 64
EXPORT = {"model_id": "ce1", "revision": 8, "sha256": HASH}
VERSION = {"modelId": "r1", "versionId": "v2", "versionNumber": 2,
           "sourceSha256": HASH, "validationStatus": "valid",
           "hasSequence": True, "steps": 10}
OPTIONS = {"view": "iso", "width": 800, "height": 800}
INTENT = {"kind": "render", "versionId": "v2", "idempotencyKey": "key1",
          "options": OPTIONS}
CHECKPOINT = {
    "schema_version": 1, "model": {"model_id": "ce1", "revision": 8},
    "mode": "free_text", "profile": "experienced",
    "requirements": [{"origin": "explicit", "text": "Blue car"}],
    "approved_deviations": [], "milestones": [{"section": "chassis", "status": "complete"}],
    "completed": ["chassis"], "remaining": ["body"], "blockers": [],
    "drafts": [], "renderer": {"modelId": "r1", "versionId": "v2",
                               "versionNumber": 2, "construction_revision": 8,
                               "sourceSha256": HASH}, "job": INTENT,
}


def resume_action(checkpoint, actual):
    if actual is None or actual["model_id"] != checkpoint["model"]["model_id"]:
        return "identify"
    return "resume" if actual["revision"] == checkpoint["model"]["revision"] else "replan"


def verified_version(export, accepted, receipt, fetched):
    return (export["model_id"] == accepted["model_id"]
            and export["revision"] == accepted["revision"]
            and all(receipt.get(k) and receipt[k] == fetched.get(k)
                    for k in ("modelId", "versionId", "versionNumber"))
            and receipt.get("sourceSha256") == fetched.get("sourceSha256") == export["sha256"]
            and receipt.get("validationStatus") == fetched.get("validationStatus") == "valid")


def transport(exact, byte_count, host_native=False):
    if not exact:
        return "blocked"
    if byte_count <= 200000:
        return "text_if_request_fits"
    return "native_if_request_fits" if host_native and byte_count <= 8 * 1024**2 else "blocked"


def ready_for_pdf(version):
    return version.get("hasSequence") is True and 1 <= version.get("steps", 0) <= 200


def reconcile(matches):
    return "verify_existing" if len(matches) == 1 else "investigate_no_blind_retry"


def retry_same_intent(previous, next_intent):
    return all(previous[k] == next_intent[k] for k in
               ("versionId", "kind", "idempotencyKey", "options"))


def result_state(job, artifact, version, intent, *, actual_image=False):
    expected_options = dict(intent["options"])
    expected_options["views"] = [expected_options.pop("view")]
    if (job.get("status") != "completed" or job.get("options") != expected_options
            or intent["versionId"] != version["versionId"]
            or any(job.get(k) != version[k] for k in ("modelId", "versionId", "sourceSha256"))
            or artifact.get("jobId") != job.get("jobId")
            or any(artifact.get(k) != version[k] for k in ("modelId", "versionId", "sourceSha256"))
            or artifact.get("mediaType") != "image/png" or not artifact.get("sha256")):
        return "unverified"
    return "image_available_for_review" if actual_image else "metadata_only"


class CheckpointAndRenderer(unittest.TestCase):
    def test_checkpoint_roundtrip(self):
        Draft202012Validator.check_schema(SCHEMA)
        loaded = json.loads(json.dumps(CHECKPOINT))
        Draft202012Validator(SCHEMA).validate(loaded)
        self.assertEqual(loaded, CHECKPOINT)

    def test_features_and_dropped_need_an_attempt(self):
        valid = Draft202012Validator(SCHEMA).is_valid
        feature = {"name": "sloping rear", "technique": "clip hinge", "status": "planned"}
        self.assertTrue(valid(dict(CHECKPOINT, features=[feature])))
        self.assertFalse(valid(dict(CHECKPOINT, features=[dict(feature, status="dropped")])))
        self.assertFalse(valid(dict(CHECKPOINT, features=[dict(feature, status="dropped", attempts=[])])))
        self.assertTrue(valid(dict(CHECKPOINT, features=[dict(feature, status="dropped", attempts=["collided"])])))

    def test_unknown_private_fields_rejected(self):
        for field in ("token", "download_url", "mpd", "placements"):
            cp = dict(CHECKPOINT, **{field: "not allowed"})
            self.assertFalse(Draft202012Validator(SCHEMA).is_valid(cp))

    def test_job_intent_required_and_typed(self):
        for changes in ({"options": {"pageSize": "A4"}},
                        {"options": dict(OPTIONS, step=1, view="front")},
                        {"status": "queued"}, {"idempotencyKey": ""}):
            cp = dict(CHECKPOINT, job=dict(INTENT, **changes))
            self.assertFalse(Draft202012Validator(SCHEMA).is_valid(cp))

    def test_resume_revision_and_identity(self):
        self.assertEqual(resume_action(CHECKPOINT, EXPORT), "resume")
        self.assertEqual(resume_action(CHECKPOINT, dict(EXPORT, revision=9)), "replan")
        self.assertEqual(resume_action(CHECKPOINT, dict(EXPORT, model_id="other")), "identify")
        self.assertEqual(resume_action(CHECKPOINT, None), "identify")

    def test_version_gate(self):
        self.assertTrue(verified_version(EXPORT, EXPORT, VERSION, VERSION))
        for change in ({"sourceSha256": "b"*64}, {"validationStatus": "invalid"},
                       {"versionId": "v3"}, {"modelId": "wrong"}):
            self.assertFalse(verified_version(EXPORT, EXPORT, VERSION, dict(VERSION, **change)))
        self.assertFalse(verified_version(EXPORT, dict(EXPORT, revision=9), VERSION, VERSION))

    def test_transport_boundaries(self):
        self.assertEqual(transport(True, 200000), "text_if_request_fits")
        self.assertEqual(transport(True, 200001), "blocked")
        self.assertEqual(transport(True, 200001, True), "native_if_request_fits")
        self.assertEqual(transport(False, 100, True), "blocked")
        self.assertEqual(transport(True, 8*1024**2+1, True), "blocked")

    def test_uncertain_upload(self):
        for matches in ([], [VERSION, VERSION]):
            self.assertEqual(reconcile(matches), "investigate_no_blind_retry")
        self.assertEqual(reconcile([VERSION]), "verify_existing")
        for upload in ({"operation":"create","name":"Car"}, {"operation":"append","modelId":"r1"}):
            intent = dict(upload, construction_revision=8, sourceSha256=HASH, comment="correlation")
            Draft202012Validator(SCHEMA).validate(dict(CHECKPOINT, pending_upload=intent))

    def test_identical_key_and_options(self):
        self.assertTrue(retry_same_intent(INTENT, copy.deepcopy(INTENT)))
        for change in ({"idempotencyKey": "new"}, {"versionId": "v3"},
                       {"options": dict(OPTIONS, width=900)}):
            self.assertFalse(retry_same_intent(INTENT, dict(INTENT, **change)))

    def test_pdf_sequence(self):
        self.assertTrue(ready_for_pdf(VERSION))
        for invalid in ({"hasSequence": False}, {"steps": 0}, {"steps": 201}):
            self.assertFalse(ready_for_pdf(dict(VERSION, **invalid)))

    def test_artifact_and_visual_evidence(self):
        job = dict(VERSION, options={"views": ["iso"], "width": 800, "height": 800},
                   jobId="j1", status="completed")
        artifact = {"jobId": "j1", "versionId": "v2", "modelId": "r1",
                    "sourceSha256": HASH, "mediaType": "image/png", "sha256": "c"*64}
        self.assertEqual(result_state(job, artifact, VERSION, INTENT), "metadata_only")
        self.assertEqual(result_state(job, artifact, VERSION, INTENT, actual_image=True),
                         "image_available_for_review")
        for status in ("failed", "cancelled", "needs_recovery", "running"):
            self.assertEqual(result_state(dict(job, status=status), artifact, VERSION, INTENT),
                             "unverified")
        self.assertEqual(result_state(job, dict(artifact, versionId="v1"), VERSION, INTENT),
                         "unverified")


if __name__ == "__main__":
    unittest.main()
