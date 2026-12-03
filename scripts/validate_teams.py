#!/usr/bin/env python3
"""Validate every team file under teams/.

Rules (kept identical to the n8n Team Setup form):
  * File path is teams/<AREA_CODE>/<TEAM_NAME>.json
  * team_name == AREA_CODE + "_" + normalized(subgroup)
  * Emails match firstname_lastname@cargill.com (lowercase)
  * data_leader, data_owner and architect are required
  * data_engineers, data_consumers, data_analysts: at most 15 each, no duplicates
  * team_name and team_id are unique across the repo

Standard library only, so the GitHub Action needs no installs.
Exit code 1 if any file fails.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEAMS = ROOT / "teams"

AREAS = {"FOOD", "SPEC", "AGT", "CORP"}
EMAIL = re.compile(r"^[a-z]+(-[a-z]+)*_[a-z]+(-[a-z]+)*@cargill\.com$")
NAME = re.compile(r"^(FOOD|SPEC|AGT|CORP)_[A-Z0-9]+(_[A-Z0-9]+)*$")
SINGLES = ("data_leader", "data_owner", "architect")
LISTS = ("data_engineers", "data_consumers", "data_analysts")
TOP_KEYS = {"team_id", "team_name", "area_code", "subgroup", "purpose", "request_id", "source", "members"}
MAX_PER_ROLE = 15
_TEST_FILE = ROOT / "config" / "test_emails.json"
TEST_EMAILS = set(json.loads(_TEST_FILE.read_text())["allowed"]) if _TEST_FILE.exists() else set()


def email_ok(v) -> bool:
    return isinstance(v, str) and (bool(EMAIL.match(v)) or v in TEST_EMAILS)


def normalize_subgroup(subgroup: str) -> str:
    s = subgroup.upper().replace("&", " AND ")
    s = re.sub(r"[^A-Z0-9]+", "_", s)
    return s.strip("_")


def check_file(path: Path) -> list[str]:
    errs = []
    rel = path.relative_to(ROOT)
    try:
        team = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        return [f"{rel}: invalid JSON ({e})"]
    if not isinstance(team, dict):
        return [f"{rel}: top level must be an object"]

    extra = set(team) - TOP_KEYS
    if extra:
        errs.append(f"{rel}: unknown fields {sorted(extra)}")
    for key in ("team_name", "area_code", "subgroup", "purpose", "members"):
        if not team.get(key):
            errs.append(f"{rel}: '{key}' is required")
    if errs:
        return errs

    area, name, subgroup = team["area_code"], team["team_name"], team["subgroup"]
    if area not in AREAS:
        errs.append(f"{rel}: area_code must be one of {sorted(AREAS)}")
    if not NAME.match(name) or len(name) > 255:
        errs.append(f"{rel}: team_name '{name}' is not [AREA]_[SUBGROUP] in upper case")
    expected = f"{area}_{normalize_subgroup(subgroup)}"
    if name != expected:
        errs.append(f"{rel}: team_name '{name}' should be '{expected}' for subgroup '{subgroup}'")
    if path.parent.name != area or path.stem != name:
        errs.append(f"{rel}: file must be at teams/{area}/{name}.json")
    if len(team["purpose"]) > 2000:
        errs.append(f"{rel}: purpose is longer than 2000 characters")

    members = team["members"]
    if not isinstance(members, dict):
        return errs + [f"{rel}: members must be an object"]
    extra = set(members) - set(SINGLES) - set(LISTS)
    if extra:
        errs.append(f"{rel}: unknown member roles {sorted(extra)}")
    for role in SINGLES:
        v = members.get(role)
        if not v:
            errs.append(f"{rel}: members.{role} is required")
        elif not email_ok(v):
            errs.append(f"{rel}: members.{role} '{v}' is not firstname_lastname@cargill.com")
    for role in LISTS:
        v = members.get(role, [])
        if not isinstance(v, list):
            errs.append(f"{rel}: members.{role} must be a list")
            continue
        if len(v) > MAX_PER_ROLE:
            errs.append(f"{rel}: members.{role} has {len(v)} people (maximum {MAX_PER_ROLE})")
        if len(set(v)) != len(v):
            errs.append(f"{rel}: members.{role} has duplicates")
        for e in v:
            if not email_ok(e):
                errs.append(f"{rel}: members.{role} '{e}' is not firstname_lastname@cargill.com")
    return errs


def main() -> int:
    files = sorted(TEAMS.rglob("*.json")) if TEAMS.exists() else []
    errors, names, ids = [], {}, {}
    for f in files:
        errors += check_file(f)
        try:
            t = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        if isinstance(t, dict):
            n, i = t.get("team_name"), t.get("team_id")
            if n in names:
                errors.append(f"duplicate team_name {n}: {names[n]} and {f.relative_to(ROOT)}")
            names.setdefault(n, f.relative_to(ROOT))
            if i:
                if i in ids:
                    errors.append(f"duplicate team_id {i}: {ids[i]} and {f.relative_to(ROOT)}")
                ids.setdefault(i, f.relative_to(ROOT))
    for e in errors:
        print(f"::error::{e}")
    print(f"Checked {len(files)} team file(s): {'FAILED' if errors else 'OK'}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
