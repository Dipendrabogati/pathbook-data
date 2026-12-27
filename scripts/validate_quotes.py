#!/usr/bin/env python3
"""Validate quotes.json before deploying to GitHub Pages."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUOTES_PATH = ROOT / "quotes.json"
MAX_BYTES = 2 * 1024 * 1024  # 2 MB cap

ISO_TIMESTAMP_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$")
HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")


def fail(msg: str) -> None:
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(1)


def req_str(obj: dict, key: str, label: str) -> str:
    val = obj.get(key)
    if not isinstance(val, str) or not val.strip():
        fail(f"{label}.{key} must be a non-empty string")
    return val.strip()


def main() -> None:
    if not QUOTES_PATH.exists():
        fail("quotes.json is missing at repository root")

    raw_bytes = QUOTES_PATH.read_bytes()
    if len(raw_bytes) > MAX_BYTES:
        fail(f"quotes.json is {len(raw_bytes)} bytes (limit: {MAX_BYTES})")

    try:
        data = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        fail(f"quotes.json is not valid UTF-8 JSON: {exc}")

    if not isinstance(data, dict):
        fail("quotes.json root must be a JSON object")

    schema_version = data.get("schemaVersion")
    if not isinstance(schema_version, int) or schema_version != 1:
        fail(f"schemaVersion must be integer 1, got {schema_version!r}")

    updated_at = data.get("updatedAt")
    if not isinstance(updated_at, str) or not ISO_TIMESTAMP_RE.match(updated_at):
        fail(f"updatedAt must be ISO UTC timestamp, got {updated_at!r}")

    categories = data.get("categories")
    if not isinstance(categories, list) or not categories:
        fail("categories must be a non-empty array")

    cat_ids: set[str] = set()
    for i, cat in enumerate(categories):
        label = f"categories[{i}]"
        if not isinstance(cat, dict):
            fail(f"{label} must be an object")
        cid = req_str(cat, "id", label)
        if cid in cat_ids:
            fail(f"duplicate category id: {cid!r}")
        cat_ids.add(cid)
        req_str(cat, "titleEn", label)
        req_str(cat, "titleNp", label)
        color = req_str(cat, "color", label)
        if not HEX_COLOR_RE.match(color):
            fail(f"{label}.color must be #RRGGBB, got {color!r}")

    bio_ids: set[str] = set()
    bio_path = ROOT / "biographies.json"
    if bio_path.exists():
        bio_data = json.loads(bio_path.read_text(encoding="utf-8"))
        bio_ids = {b["id"] for b in bio_data.get("biographies", []) if isinstance(b, dict) and "id" in b}

    quotes = data.get("quotes")
    if not isinstance(quotes, list) or not quotes:
        fail("quotes must be a non-empty array")

    seen_ids: set[str] = set()
    for i, q in enumerate(quotes):
        label = f"quotes[{i}]"
        if not isinstance(q, dict):
            fail(f"{label} must be an object")
        qid = req_str(q, "id", label)
        if qid in seen_ids:
            fail(f"duplicate quote id: {qid!r}")
        seen_ids.add(qid)

        cat = req_str(q, "category", label)
        if cat not in cat_ids:
            fail(f"{label}.category {cat!r} not in {sorted(cat_ids)}")

        for key in ("en", "byEn", "ne", "byNe"):
            req_str(q, key, label)

        bio_id = q.get("bioId")
        if bio_id is not None:
            if not isinstance(bio_id, str) or (bio_ids and bio_id not in bio_ids):
                fail(f"{label}.bioId {bio_id!r} not found in biographies.json")

    print(f"OK: {len(categories)} categories, {len(quotes)} quotes, {len(raw_bytes):,} bytes validated.")


if __name__ == "__main__":
    main()
