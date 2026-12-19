"""SCI-03 private snapshot preparation and create-only S3 archive.

No downloads or deployment. Capture without --write is an offline dry run.
"""
import argparse
import base64
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

MAX_BYTES = 64 * 1024 * 1024
STATUS = {"captured", "unavailable", "not_authorized"}
_SHA = re.compile(r"[0-9a-f]{64}")
_ID = re.compile(r"[A-Za-z0-9_-]{1,100}")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


def identifier(value):
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise ValueError("Invalid capture or source ID")
    return value


def nonempty(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Missing reviewed metadata")
    return value


def utc(value):
    if not isinstance(value, str) or not value.endswith("Z"):
        raise ValueError("Expected UTC timestamp ending in Z")
    result = datetime.fromisoformat(value[:-1] + "+00:00")
    if result.tzinfo != timezone.utc or "T" not in value:
        raise ValueError("Expected UTC timestamp")
    return result


def source_url(value):
    url = urlsplit(nonempty(value))
    # Store a credential-free official source pointer, not secret API URLs.
    if url.scheme != "https" or not url.hostname or url.username or url.password or url.query or url.fragment:
        raise ValueError("Expected credential-free HTTPS source pointer")
    return value


def object_key(sha):
    if not isinstance(sha, str) or not _SHA.fullmatch(sha):
        raise ValueError("Invalid SHA-256")
    return "objects/sha256/" + sha


def read_private(root, relative):
    relative = Path(relative)
    path = (root / relative).resolve()
    repo = Path(__file__).resolve().parents[1]
    if (relative.is_absolute() or not path.is_relative_to(root) or
            path.is_relative_to(repo) or not path.is_file()):
        raise ValueError("Expected file inside private staging root")
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if not raw or len(raw) > MAX_BYTES:
        raise ValueError("Empty or oversized archive input")
    return raw


def prepare(capture, staging_root):
    """Validate explicit source dispositions and read authorized staged files only."""
    if capture.get("schema_version") != 1:
        raise ValueError("Unsupported capture schema")
    root = Path(staging_root).resolve(strict=True)
    repo = Path(__file__).resolve().parents[1]
    if not root.is_dir() or root.is_relative_to(repo):
        raise ValueError("Stage files outside the repository")
    run_id = identifier(capture["run_id"])
    start, end = map(utc, (capture["started_at"], capture["finished_at"]))
    if start > end:
        raise ValueError("Capture finish precedes start")
    revision = capture["git_commit"]
    if not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("Expected full Git commit SHA")
    manifest = {
        "schema_version": 1,
        "run_id": run_id,
        "started_at": capture["started_at"],
        "finished_at": capture["finished_at"],
        "git_commit": revision,
        "model_revision": nonempty(capture["model_revision"]),
        "entries": [],
    }
    if not isinstance(capture["entries"], list) or not capture["entries"]:
        raise ValueError("Expected inventory of capture entries")
    expected = capture["expected_source_ids"]
    if not isinstance(expected, list) or not expected:
        raise ValueError("Expected nonempty planned source IDs")
    planned = {identifier(item) for item in expected}
    if len(planned) != len(expected):
        raise ValueError("Duplicate planned source ID")
    manifest["expected_source_ids"] = sorted(planned)
    seen, payloads = set(), {}
    for item in capture["entries"]:
        source_id = identifier(item["source_id"])
        if source_id in seen:
            raise ValueError("Duplicate source ID")
        seen.add(source_id)
        status = item["status"]
        if status not in STATUS or item["kind"] not in ("raw", "derived", "research"):
            raise ValueError("Unknown archive status or kind")
        entry = {"source_id": source_id, "kind": item["kind"], "status": status,
                 "source_url": source_url(item["source_url"])}
        if status == "captured":
            # A private-storage rights review is required independently of public
            # redistribution clearance. The code cannot authenticate this review.
            if item.get("private_storage_allowed") is not True:
                raise ValueError("Private storage authorization required")
            entry["rights_review"] = nonempty(item["rights_review"])
            retrieved = utc(item["retrieved_at"])
            if not start <= retrieved <= end:
                raise ValueError("Retrieval time outside capture")
            entry["retrieved_at"] = item["retrieved_at"]
            raw = read_private(root, item["path"])
            sha = digest(raw)
            if item["expected_sha256"] != sha:
                raise ValueError("Staged bytes do not match capture checksum")
            entry.update(sha256=sha, size_bytes=len(raw), object_key=object_key(sha))
            payloads[sha] = raw
        else:
            # Missing and blocked sources are recorded, never treated as unchanged.
            if "path" in item or "expected_sha256" in item:
                raise ValueError("Blocked/missing entry must not have a payload")
            entry["reason"] = nonempty(item["reason"])
        # Release dates/version labels are upstream assertions, not retrieval dates.
        for field in ("release_date", "source_version"):
            if item.get(field) is not None:
                entry[field] = nonempty(item[field])
        manifest["entries"].append(entry)
    if seen != planned:
        raise ValueError("Capture inventory differs from planned source IDs")
    manifest["entries"].sort(key=lambda entry: entry["source_id"])
    manifest["status"] = ("complete" if all(e["status"] == "captured" for e in manifest["entries"])
                          else "partial")
    return manifest, payloads


class S3Archive:
    """Versioned immutable object writes; never delete, list, or change retention."""

    def __init__(self, client, bucket, expected_owner):
        self.client = client
        self.bucket = nonempty(bucket)
        if not isinstance(expected_owner, str) or not re.fullmatch(r"[0-9]{12}", expected_owner):
            raise ValueError("Expected 12-digit AWS account ID")
        self.common = {"Bucket": bucket, "ExpectedBucketOwner": expected_owner}

    def check_ready(self):
        if self.client.get_bucket_versioning(**self.common).get("Status") != "Enabled":
            raise ValueError("Archive requires enabled S3 versioning")
        lock = self.client.get_object_lock_configuration(**self.common)["ObjectLockConfiguration"]
        retention = lock.get("Rule", {}).get("DefaultRetention", {})
        if (lock.get("ObjectLockEnabled") != "Enabled" or
                retention.get("Mode") != "GOVERNANCE" or
                retention.get("Days", 0) < 730):
            raise ValueError("Archive requires 730-day governance retention")

    def read(self, key, version_id=None):
        args = dict(self.common, Key=key)
        if version_id is not None:
            args["VersionId"] = version_id
        response = self.client.get_object(**args)
        stream = response["Body"]
        try:
            raw = stream.read(MAX_BYTES + 1)
        finally:
            stream.close()
        version = response.get("VersionId")
        if (not version or version == "null" or
                (version_id is not None and version != version_id) or len(raw) > MAX_BYTES):
            raise ValueError("Invalid archive version or size")
        return raw, version

    def put(self, key, raw):
        if not raw or len(raw) > MAX_BYTES:
            raise ValueError("Empty or oversized object")
        sha = digest(raw)
        if key.startswith("objects/") and key != object_key(sha):
            raise ValueError("Content-addressed object key mismatch")
        try:
            response = self.client.put_object(
                **self.common, Key=key, Body=raw, IfNoneMatch="*",
                ChecksumAlgorithm="SHA256",
                ChecksumSHA256=base64.b64encode(hashlib.sha256(raw).digest()).decode("ascii"),
                ServerSideEncryption="AES256",
            )
        except Exception as error:
            # Only an existing-key precondition failure permits deduplication.
            code = getattr(error, "response", {}).get("Error", {}).get("Code")
            if code not in ("PreconditionFailed", "412"):
                raise
            existing, version = self.read(key)
        else:
            version = response.get("VersionId")
            if not version or version == "null":
                raise ValueError("S3 did not return a version ID")
            existing, _ = self.read(key, version)
        if existing != raw:
            raise ValueError("Existing archive bytes differ; refusing overwrite")
        return {"key": key, "version_id": version, "sha256": sha, "size_bytes": len(raw)}

    def verify(self, receipt):
        raw, _ = self.read(receipt["key"], receipt["version_id"])
        if digest(raw) != receipt["sha256"] or len(raw) != receipt["size_bytes"]:
            raise ValueError("Archived bytes do not match receipt")
        return raw


def persist(manifest, payloads, archive):
    """Publish manifest only after all captured objects are verified."""
    archive.check_ready()
    refs = {sha: archive.put(object_key(sha), raw) for sha, raw in sorted(payloads.items())}
    # Avoid mutating preparation input; retries with the same capture must be identical.
    result = json.loads(canonical(manifest))
    for entry in result["entries"]:
        if entry["status"] == "captured":
            entry["object"] = refs[entry["sha256"]]
    date = utc(result["started_at"]).date().isoformat()
    key = f"manifests/{date}/{identifier(result['run_id'])}.json"
    return archive.put(key, canonical(result))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--staging-root", type=Path, required=True)
    parser.add_argument("--write", action="store_true", help="Explicitly enable AWS writes")
    parser.add_argument("--bucket")
    parser.add_argument("--expected-owner")
    args = parser.parse_args()
    manifest, payloads = prepare(json.loads(args.capture.read_bytes()), args.staging_root)
    if not args.write:
        print(json.dumps({"mode": "dry-run", "status": manifest["status"],
                          "entries": len(manifest["entries"]), "unique_objects": len(payloads),
                          "unique_bytes": sum(map(len, payloads.values())),
                          "preparation_sha256": digest(canonical(manifest))}, indent=2))
        return
    if not args.bucket or not args.expected_owner:
        parser.error("--write requires --bucket and --expected-owner")
    import boto3  # Optional; never imported for offline tests/dry runs.
    archive = S3Archive(boto3.client("s3", region_name="us-west-2"), args.bucket, args.expected_owner)
    receipt = persist(manifest, payloads, archive)
    print(json.dumps({"mode": "written", "status": manifest["status"], "manifest": receipt}, indent=2))


if __name__ == "__main__":
    main()
