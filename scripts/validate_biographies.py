#!/usr/bin/env python3
"""Validate biographies.json before deploying to GitHub Pages."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIO_PATH = ROOT / "biographies.json"
MAX_BIO_BYTES = 2 * 1024 * 1024  # 2 MB cap for fast mobile fetches

ALLOWED_REGIONS = {"nepal", "world"}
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


def check_https(url: str, label: str) -> None:
    if not url.startswith("https://") or len(url) <= len("https://"):
        fail(f"{label} must be an https:// URL, got {url!r}")
    if any(ch.isspace() for ch in url):
        fail(f"{label} must not contain whitespace, got {url!r}")


def validate_locale(loc: object, label: str) -> None:
    if not isinstance(loc, dict):
        fail(f"{label} must be an object")
    for key in ("name", "tagline", "birthPlace", "summary"):
        req_str(loc, key, label)

    sections = loc.get("sections")
    if not isinstance(sections, list) or len(sections) < 2:
        fail(f"{label}.sections must have at least 2 detailed sections")
    for i, sec in enumerate(sections):
        if not isinstance(sec, dict):
            fail(f"{label}.sections[{i}] must be an object")
        req_str(sec, "heading", f"{label}.sections[{i}]")
        req_str(sec, "body", f"{label}.sections[{i}]")

    facts = loc.get("quickFacts", [])
    if not isinstance(facts, list):
        fail(f"{label}.quickFacts must be an array")
    for i, fact in enumerate(facts):
        if not isinstance(fact, dict):
            fail(f"{label}.quickFacts[{i}] must be an object")
        req_str(fact, "label", f"{label}.quickFacts[{i}]")
        req_str(fact, "value", f"{label}.quickFacts[{i}]")

    timeline = loc.get("timeline", [])
    if not isinstance(timeline, list):
        fail(f"{label}.timeline must be an array")
    for i, item in enumerate(timeline):
        if not isinstance(item, dict):
            fail(f"{label}.timeline[{i}] must be an object")
        req_str(item, "year", f"{label}.timeline[{i}]")
        req_str(item, "event", f"{label}.timeline[{i}]")


def main() -> None:
    if not BIO_PATH.exists():
        fail("biographies.json is missing at repository root")

    raw_bytes = BIO_PATH.read_bytes()
    if len(raw_bytes) > MAX_BIO_BYTES:
        fail(f"biographies.json is {len(raw_bytes)} bytes (limit: {MAX_BIO_BYTES})")

    try:
        data = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        fail(f"biographies.json is not valid UTF-8 JSON: {exc}")

    if not isinstance(data, dict):
        fail("biographies.json root must be a JSON object")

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

    bios = data.get("biographies")
    if not isinstance(bios, list) or not bios:
        fail("biographies must be a non-empty array")

    seen_ids: set[str] = set()
    for i, bio in enumerate(bios):
        label = f"biographies[{i}]"
        if not isinstance(bio, dict):
            fail(f"{label} must be an object")
        bid = req_str(bio, "id", label)
        if bid in seen_ids:
            fail(f"duplicate biography id: {bid!r}")
        seen_ids.add(bid)

        category = req_str(bio, "category", label)
        if category not in cat_ids:
            fail(f"{label}.category {category!r} not in defined categories {sorted(cat_ids)}")

        region = req_str(bio, "region", label)
        if region not in ALLOWED_REGIONS:
            fail(f"{label}.region must be one of {sorted(ALLOWED_REGIONS)}, got {region!r}")

        req_str(bio, "lifespan", label)
        req_str(bio, "lifespanNp", label)

        image_url = bio.get("imageUrl")
        if image_url is not None:
            if not isinstance(image_url, str) or not image_url.strip():
                fail(f"{label}.imageUrl must be null or a non-empty https:// URL")
            check_https(image_url.strip(), f"{label}.imageUrl")

        for src in bio.get("sources", []):
            if not isinstance(src, str) or not src.strip():
                fail(f"{label}.sources entries must be non-empty strings")
            check_https(src.strip(), f"{label}.sources")

        validate_locale(bio.get("en"), f"{label}.en")
        validate_locale(bio.get("ne"), f"{label}.ne")

    print(
        f"OK: {len(categories)} categories, {len(bios)} biographies, "
        f"{len(raw_bytes):,} bytes validated."
    )


if __name__ == "__main__":
    main()
