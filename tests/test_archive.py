import base64
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from provenance.archive import S3Archive, canonical, digest, object_key, persist, prepare


class ExistingKey(Exception):
    response = {"Error": {"Code": "PreconditionFailed"}}


class FakeS3:
    def __init__(self):
        self.objects = {}
        self.writes = 0
        self.versioning = "Enabled"
        self.mode = "GOVERNANCE"

    def get_bucket_versioning(self, **kwargs):
        self.assert_owner(kwargs)
        return {"Status": self.versioning}

    def get_object_lock_configuration(self, **kwargs):
        self.assert_owner(kwargs)
        return {"ObjectLockConfiguration": {"ObjectLockEnabled": "Enabled",
                "Rule": {"DefaultRetention": {"Days": 730, "Mode": self.mode}}}}

    @staticmethod
    def assert_owner(kwargs):
        assert kwargs["ExpectedBucketOwner"] == "123456789012"
        assert kwargs["Bucket"] == "fictional-test-archive"

    def put_object(self, **kwargs):
        self.assert_owner(kwargs)
        assert kwargs["IfNoneMatch"] == "*"
        assert kwargs["ServerSideEncryption"] == "AES256"
        assert kwargs["ChecksumAlgorithm"] == "SHA256"
        raw, key = kwargs["Body"], kwargs["Key"]
        assert kwargs["ChecksumSHA256"] == base64.b64encode(hashlib.sha256(raw).digest()).decode()
        if key in self.objects:
            raise ExistingKey()
        self.writes += 1
        version = str(self.writes)
        self.objects[key] = (raw, version)
        return {"VersionId": version}

    def get_object(self, **kwargs):
        self.assert_owner(kwargs)
        raw, version = self.objects[kwargs["Key"]]
        if "VersionId" in kwargs:
            assert kwargs["VersionId"] == version
        return {"Body": io.BytesIO(raw), "VersionId": version}


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.raw = b"fictional,example\n1,2\n"
        (self.root / "example.csv").write_bytes(self.raw)
        self.entry = {
            "source_id": "fictional-source", "source_url": "https://example.com/example.csv",
            "kind": "raw", "status": "captured", "private_storage_allowed": True,
            "rights_review": "fictional-test-only", "retrieved_at": "2026-02-01T00:01:00Z",
            "path": "example.csv", "expected_sha256": digest(self.raw),
        }
        self.capture = {
            "schema_version": 1, "run_id": "test-run", "git_commit": "a" * 40,
            "model_revision": "fictional", "started_at": "2026-02-01T00:00:00Z",
            "finished_at": "2026-02-01T00:02:00Z", "entries": [self.entry],
            "expected_source_ids": ["fictional-source"],
        }
        self.s3 = FakeS3()
        self.archive = S3Archive(self.s3, "fictional-test-archive", "123456789012")

    def prepared(self):
        return prepare(self.capture, self.root)

    def test_dedup_same_run_and_later_run(self):
        manifest, blobs = self.prepared()
        receipt = persist(manifest, blobs, self.archive)
        self.assertEqual(self.s3.writes, 2)
        self.assertEqual(persist(manifest, blobs, self.archive), receipt)
        self.assertEqual(self.s3.writes, 2)
        self.capture["run_id"] = "another-run"
        later = persist(*self.prepared(), self.archive)
        self.assertEqual(self.s3.writes, 3)
        doc = json.loads(self.archive.verify(later))
        self.assertEqual(self.archive.verify(doc["entries"][0]["object"]), self.raw)
        self.assertEqual(doc["entries"][0]["object"]["version_id"], "1")
        self.assertNotIn("path", doc["entries"][0])

    def test_staging_tampered(self):
        (self.root / "example.csv").write_bytes(b"altered")
        with self.assertRaisesRegex(ValueError, "checksum"):
            self.prepared()

    def test_authorization_required(self):
        self.entry["private_storage_allowed"] = False
        with self.assertRaisesRegex(ValueError, "authorization"):
            self.prepared()

    def test_no_payload_for_not_authorized(self):
        self.entry.update(status="not_authorized", reason="pending")
        with self.assertRaisesRegex(ValueError, "must not have a payload"):
            self.prepared()

    def test_partial_capture_has_manifest_not_payload(self):
        self.entry.pop("path")
        self.entry.pop("expected_sha256")
        self.entry.update(status="unavailable", reason="source timeout")
        manifest, blobs = self.prepared()
        self.assertEqual(manifest["status"], "partial")
        self.assertEqual(blobs, {})
        receipt = persist(manifest, blobs, self.archive)
        self.assertEqual(self.s3.writes, 1)
        self.assertEqual(json.loads(self.archive.verify(receipt))["entries"][0]["status"], "unavailable")

    def test_absolute_path_rejected(self):
        self.entry["path"] = str(self.root / "example.csv")
        with self.assertRaisesRegex(ValueError, "private staging"):
            self.prepared()

    def test_symlink_escape(self):
        with tempfile.TemporaryDirectory() as outside:
            p = Path(outside) / "outside.csv"
            p.write_bytes(self.raw)
            (self.root / "link.csv").symlink_to(p)
            self.entry["path"] = "link.csv"
            with self.assertRaisesRegex(ValueError, "private staging"):
                self.prepared()

    def test_secret_query_rejected(self):
        self.entry["source_url"] += "?api_key=fictional-secret"
        with self.assertRaisesRegex(ValueError, "credential-free"):
            self.prepared()

    def test_duplicate_source_rejected(self):
        self.capture["entries"].append(dict(self.entry))
        with self.assertRaisesRegex(ValueError, "Duplicate source"):
            self.prepared()

    def test_retrieval_outside_capture(self):
        self.entry["retrieved_at"] = "2026-02-02T00:00:00Z"
        with self.assertRaisesRegex(ValueError, "outside capture"):
            self.prepared()

    def test_conflicting_run_cannot_overwrite_manifest(self):
        manifest, blobs = self.prepared()
        receipt = persist(manifest, blobs, self.archive)
        original = self.archive.verify(receipt)
        manifest["model_revision"] = "other-model"
        with self.assertRaisesRegex(ValueError, "refusing overwrite"):
            persist(manifest, blobs, self.archive)
        self.assertEqual(self.archive.verify(receipt), original)

    def test_corrupt_existing_object_rejected(self):
        self.s3.objects[object_key(digest(self.raw))] = (b"corrupt", "1")
        with self.assertRaisesRegex(ValueError, "refusing overwrite"):
            persist(*self.prepared(), self.archive)
        self.assertFalse(any(k.startswith("manifests/") for k in self.s3.objects))

    def test_receipt_verification_detects_corruption(self):
        receipt = persist(*self.prepared(), self.archive)
        self.s3.objects[receipt["key"]] = (b"corrupt", receipt["version_id"])
        with self.assertRaisesRegex(ValueError, "do not match"):
            self.archive.verify(receipt)

    def test_versioning_required(self):
        self.s3.versioning = "Suspended"
        with self.assertRaisesRegex(ValueError, "versioning"):
            persist(*self.prepared(), self.archive)
        self.assertEqual(self.s3.writes, 0)

    def test_governance_required(self):
        self.s3.mode = "COMPLIANCE"
        with self.assertRaisesRegex(ValueError, "governance"):
            persist(*self.prepared(), self.archive)
        self.assertEqual(self.s3.writes, 0)

    def test_canonical_manifest(self):
        self.assertEqual(canonical({"b": 1, "a": 2}), b'{"a":2,"b":1}\n')

    def test_omitted_planned_source_rejected(self):
        self.capture["expected_source_ids"].append("missing-source")
        with self.assertRaisesRegex(ValueError, "inventory differs"):
            self.prepared()

    def test_changed_payload_new_object(self):
        first = persist(*self.prepared(), self.archive)
        new = b"fictional,example\n3,4\n"
        (self.root / "example.csv").write_bytes(new)
        self.entry["expected_sha256"] = digest(new)
        self.capture["run_id"] = "new-run"
        second = persist(*self.prepared(), self.archive)
        self.assertEqual(self.s3.writes, 4)
        for receipt, expected in ((first, self.raw), (second, new)):
            manifest = json.loads(self.archive.verify(receipt))
            self.assertEqual(self.archive.verify(manifest["entries"][0]["object"]), expected)
