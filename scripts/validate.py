#!/usr/bin/env python3
"""Validate notices.json (portals, notices, and optional packs) before deploying."""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NOTICES_PATH = ROOT / "notices.json"
MAX_NOTICES_BYTES = 250 * 1024

ALLOWED_GOAL_IDS = {
    "psc",
    "driving",
    "after-see",
    "health-licence",
    "technical-psc",
    "engineering",
    "medical",
    "tsc",
    "security",
    "banking",
    "all",
}
ALLOWED_PORTAL_CATEGORIES = {
    "portal",
    "application",
    "result",
    "syllabus",
    "admit_card",
    "textbook",
}
ALLOWED_NOTICE_TYPES = {
    "vacancy",
    "deadline",
    "exam_date",
    "result",
    "syllabus",
    "update",
}
ALLOWED_OPEN_MODES = {"in_app", "external"}
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ISO_TIMESTAMP_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$")

REQUIRED_PORTAL_KEYS = {
    "id",
    "organization",
    "title",
    "summary",
    "category",
    "goalIds",
    "url",
}
REQUIRED_NOTICE_KEYS = {
    "id",
    "title",
    "summary",
    "type",
    "goalIds",
    "date",
    "url",
}
REQUIRED_PACK_KEYS = {"id", "examType", "version", "path", "sha256", "sizeBytes"}


def fail(msg: str) -> None:
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(1)


def validate_non_empty_str(obj: dict, key: str, label: str) -> str:
    val = obj.get(key)
    if not isinstance(val, str) or not val.strip():
        fail(f"{label}.{key} must be a non-empty string")
    return val.strip()


def validate_https_url(url: str, label: str) -> None:
    if not url.startswith("https://") or len(url) <= len("https://"):
        fail(f"{label}.url must start with https://, got {url!r}")
    if any(ch.isspace() for ch in url):
        fail(f"{label}.url must not contain whitespace, got {url!r}")


def validate_goal_ids(goal_ids: object, label: str) -> None:
    if not isinstance(goal_ids, list) or not goal_ids:
        fail(f"{label}.goalIds must be a non-empty array")
    for gid in goal_ids:
        if not isinstance(gid, str) or gid not in ALLOWED_GOAL_IDS:
            fail(
                f"{label}.goalIds contains invalid id {gid!r} "
                f"(allowed: {sorted(ALLOWED_GOAL_IDS)})"
            )


def main() -> None:
    if not NOTICES_PATH.exists():
        fail("notices.json is missing at repository root")

    raw_bytes = NOTICES_PATH.read_bytes()
    if len(raw_bytes) > MAX_NOTICES_BYTES:
        fail(
            f"notices.json is {len(raw_bytes)} bytes (limit: {MAX_NOTICES_BYTES} bytes)"
        )

    try:
        data = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        fail(f"notices.json is not valid UTF-8 JSON: {exc}")

    if not isinstance(data, dict):
        fail("notices.json root must be a JSON object")

    schema_version = data.get("schemaVersion")
    if not isinstance(schema_version, int) or schema_version != 1:
        fail(f"schemaVersion must be integer 1, got {schema_version!r}")

    updated_at = data.get("updatedAt")
    if not isinstance(updated_at, str) or not ISO_TIMESTAMP_RE.match(updated_at):
        fail(f"updatedAt must be ISO UTC timestamp (YYYY-MM-DDTHH:MM:SSZ), got {updated_at!r}")

    # Validate portals
    portals = data.get("portals")
    if not isinstance(portals, list):
        fail("notices.json must contain a 'portals' array")

    seen_portal_ids: set[str] = set()
    for i, item in enumerate(portals):
        label = f"portals[{i}]"
        if not isinstance(item, dict):
            fail(f"{label} must be an object")

        missing = REQUIRED_PORTAL_KEYS - item.keys()
        if missing:
            fail(f"{label} missing keys: {sorted(missing)}")

        pid = validate_non_empty_str(item, "id", label)
        if pid in seen_portal_ids:
            fail(f"duplicate portal id: {pid!r}")
        seen_portal_ids.add(pid)

        for key in ("organization", "title", "summary"):
            validate_non_empty_str(item, key, label)

        category = validate_non_empty_str(item, "category", label)
        if category not in ALLOWED_PORTAL_CATEGORIES:
            fail(
                f"{label}.category must be one of {sorted(ALLOWED_PORTAL_CATEGORIES)}, got {category!r}"
            )

        validate_goal_ids(item.get("goalIds"), label)
        if "actionLabel" in item and item["actionLabel"] is not None:
            validate_non_empty_str(item, "actionLabel", label)
        if "openMode" in item and item["openMode"] is not None:
            mode = validate_non_empty_str(item, "openMode", label)
            if mode not in ALLOWED_OPEN_MODES:
                fail(
                    f"{label}.openMode must be one of {sorted(ALLOWED_OPEN_MODES)}, got {mode!r}"
                )
        validate_https_url(validate_non_empty_str(item, "url", label), label)

    # Validate notices
    notices = data.get("notices")
    if not isinstance(notices, list):
        fail("notices.json must contain a 'notices' array")

    seen_notice_ids: set[str] = set()
    for i, item in enumerate(notices):
        label = f"notices[{i}]"
        if not isinstance(item, dict):
            fail(f"{label} must be an object")

        missing = REQUIRED_NOTICE_KEYS - item.keys()
        if missing:
            fail(f"{label} missing keys: {sorted(missing)}")

        nid = validate_non_empty_str(item, "id", label)
        if nid in seen_notice_ids:
            fail(f"duplicate notice id: {nid!r}")
        seen_notice_ids.add(nid)

        for key in ("title", "summary"):
            validate_non_empty_str(item, key, label)

        ntype = validate_non_empty_str(item, "type", label)
        if ntype not in ALLOWED_NOTICE_TYPES:
            fail(
                f"{label}.type must be one of {sorted(ALLOWED_NOTICE_TYPES)}, got {ntype!r}"
            )

        validate_goal_ids(item.get("goalIds"), label)

        date_str = validate_non_empty_str(item, "date", label)
        if not DATE_RE.match(date_str):
            fail(f"{label}.date must be YYYY-MM-DD, got {date_str!r}")

        if "deadline" in item and item["deadline"] is not None:
            deadline = validate_non_empty_str(item, "deadline", label)
            if not DATE_RE.match(deadline):
                fail(f"{label}.deadline must be YYYY-MM-DD, got {deadline!r}")
            if deadline < date_str:
                fail(f"{label}.deadline ({deadline}) must be >= date ({date_str})")

        if "pinned" in item and not isinstance(item["pinned"], bool):
            fail(f"{label}.pinned must be a boolean")

        if "openMode" in item and item["openMode"] is not None:
            mode = validate_non_empty_str(item, "openMode", label)
            if mode not in ALLOWED_OPEN_MODES:
                fail(
                    f"{label}.openMode must be one of {sorted(ALLOWED_OPEN_MODES)}, got {mode!r}"
                )

        validate_https_url(validate_non_empty_str(item, "url", label), label)

    # Validate optional downloadable packs
    packs = data.get("packs", [])
    if not isinstance(packs, list):
        fail("notices.json 'packs' field must be an array")

    seen_pack_ids: set[str] = set()
    for i, pack in enumerate(packs):
        label = f"packs[{i}]"
        if not isinstance(pack, dict):
            fail(f"{label} must be an object")

        missing = REQUIRED_PACK_KEYS - pack.keys()
        if missing:
            fail(f"{label} missing keys: {sorted(missing)}")

        pid = validate_non_empty_str(pack, "id", label)
        if pid in seen_pack_ids:
            fail(f"duplicate pack id: {pid!r}")
        seen_pack_ids.add(pid)

        rel_path = pack["path"]
        if not isinstance(rel_path, str) or rel_path.startswith("/") or ".." in rel_path:
            fail(f"{label}.path must be a safe relative path, got {rel_path!r}")

        file_path = ROOT / rel_path
        if not file_path.is_file():
            fail(f"{label}.path does not exist: {rel_path}")

        content = file_path.read_bytes()
        expected_size = pack["sizeBytes"]
        if not isinstance(expected_size, int) or expected_size != len(content):
            fail(
                f"{label}.sizeBytes mismatch: declared {expected_size}, actual {len(content)}"
            )

        actual_sha = hashlib.sha256(content).hexdigest()
        if str(pack["sha256"]).lower() != actual_sha:
            fail(
                f"{label}.sha256 mismatch: declared {pack['sha256']}, actual {actual_sha}"
            )

        if file_path.suffix == ".json":
            try:
                json.loads(content.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                fail(f"{label} ({rel_path}) is not valid JSON: {exc}")

    print(
        f"OK: {len(portals)} portal(s), {len(notices)} notice(s), "
        f"{len(packs)} pack(s), {len(raw_bytes)} bytes validated."
    )


if __name__ == "__main__":
    main()
