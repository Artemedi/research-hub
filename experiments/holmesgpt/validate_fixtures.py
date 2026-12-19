#!/usr/bin/env python3
"""Offline fixture validator for the HolmesGPT AKUZ pilot."""
from __future__ import annotations
import json
from pathlib import Path
import sys

REQUIRED_REAL = {"case_id", "source", "window_utc", "facts", "oracle"}
REQUIRED_SYN = {"case_id", "title", "facts", "oracle"}

def load(path: Path):
    with path.open(encoding="utf-8") as handle:
        value = json.load(handle)
    if not isinstance(value, list) or not value:
        raise ValueError(f"{path}: expected non-empty JSON array")
    return value

def main() -> int:
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("experiments/holmesgpt/fixtures")
    real = load(Path(sys.argv[2])) if len(sys.argv) > 2 else []
    synthetic = load(root / "2026-12-19-synthetic-cases.json")
    ids = set()
    for item in real:
        missing = REQUIRED_REAL - item.keys()
        if missing:
            raise ValueError(f"real {item.get('case_id')}: missing {sorted(missing)}")
        ids.add(item["case_id"])
    for item in synthetic:
        missing = REQUIRED_SYN - item.keys()
        if missing:
            raise ValueError(f"synthetic {item.get('case_id')}: missing {sorted(missing)}")
        ids.add(item["case_id"])
    for item in real + synthetic:
        facts = item["facts"]
        if not isinstance(facts, list) or not facts or not all(
            isinstance(fact, str) and fact.strip() for fact in facts
        ):
            raise ValueError("Expected a non-empty list of observation strings")
    if len(ids) != len(real) + len(synthetic):
        raise ValueError("case_id values must be unique")
    print(f"PASS fixtures={len(ids)} real={len(real)} synthetic={len(synthetic)}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
