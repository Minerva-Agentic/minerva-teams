#!/usr/bin/env python3
"""Validate a Minerva area repo (minerva-food, minerva-spec, minerva-agt, minerva-corp).

Usage: python validate_minerva.py [REPO_ROOT]     (default: current directory)

The source of truth for this file is Minerva-Agentic/minerva-teams/scripts/.
Area repos carry a managed copy in .minerva/ -- do not edit the copy.

Layout checked:
  area.json                                    {"area_code": "CORP", ...}
  teams/<TEAM_NAME>/team.json                  one per team
  teams/<TEAM_NAME>/products/<PRODUCT>/product.json

Team rules (same as the n8n Team Setup form):
  * folder name == team_name == AREA_CODE + "_" + normalized(subgroup)
  * area_code == the repo's area
  * emails are firstname_lastname@cargill.com (or listed test addresses)
  * data_leader, data_owner, architect required; list roles <= 15, no duplicates
  * github_usernames keys must be team members
  * team_name and team_id unique

Product rules:
  * folder name == product_name (UPPER_SNAKE); full_name == TEAM__PRODUCT
  * team_name == the folder's team
  * classification in Public/Internal/Confidential/Restricted
  * Confidential/Restricted need approval.status APPROVED by the team's data_owner
  * product_name and product_id unique within the repo

Standard library only. Exit code 1 on any error.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path.cwd()
HERE = Path(__file__).resolve().parent

AREAS = {"FOOD", "SPEC", "AGT", "CORP"}
EMAIL = re.compile(r"^[a-z]+(-[a-z]+)*_[a-z]+(-[a-z]+)*@cargill\.com$")
TEAM_NAME = re.compile(r"^(FOOD|SPEC|AGT|CORP)_[A-Z0-9]+(_[A-Z0-9]+)*$")
PRODUCT_NAME = re.compile(r"^[A-Z0-9]+(_[A-Z0-9]+)*$")
GH_USER = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9]|-(?=[A-Za-z0-9])){0,38}$")
SINGLES = ("data_leader", "data_owner", "architect")
LISTS = ("data_engineers", "data_consumers", "data_analysts")
TEAM_KEYS = {"team_id", "team_name", "area_code", "subgroup", "purpose", "request_id", "source",
             "members", "github_usernames"}
PRODUCT_KEYS = {"product_id", "product_name", "full_name", "team_name", "display_name", "description",
                "business_purpose", "owner", "classification", "domain", "source_systems", "output_ports",
                "refresh_sla", "consumers", "status", "approval", "snowflake", "request_id", "source"}
CLASSES = {"Public", "Internal", "Confidential", "Restricted"}
NEEDS_APPROVAL = {"Confidential", "Restricted"}
STATUSES = {"REGISTERED", "PROVISIONED", "PENDING_APPROVAL", "RETIRED"}
MAX_PER_ROLE = 15


def _load_test_emails() -> set:
    for p in (ROOT / ".minerva" / "test_emails.json", HERE / "test_emails.json",
              HERE.parent / "config" / "test_emails.json"):
        if p.exists():
            return set(json.loads(p.read_text())["allowed"])
    return set()


TEST_EMAILS = _load_test_emails()


def email_ok(v) -> bool:
    return isinstance(v, str) and (bool(EMAIL.match(v)) or v in TEST_EMAILS)


def normalize(s: str) -> str:
    s = s.upper().replace("&", " AND ")
    return re.sub(r"[^A-Z0-9]+", "_", s).strip("_")


def load(path: Path, errs: list):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        errs.append(f"{path.relative_to(ROOT)}: invalid JSON ({e})")
        return None
    if not isinstance(data, dict):
        errs.append(f"{path.relative_to(ROOT)}: top level must be an object")
        return None
    return data


def check_team(path: Path, area: str, errs: list):
    rel = path.relative_to(ROOT)
    team = load(path, errs)
    if team is None:
        return None
    extra = set(team) - TEAM_KEYS
    if extra:
        errs.append(f"{rel}: unknown fields {sorted(extra)}")
    for key in ("team_name", "area_code", "subgroup", "purpose", "members"):
        if not team.get(key):
            errs.append(f"{rel}: '{key}' is required")
            return None
    name, subgroup = team["team_name"], team["subgroup"]
    if team["area_code"] != area:
        errs.append(f"{rel}: area_code '{team['area_code']}' does not belong in the {area} repo")
    if not TEAM_NAME.match(name) or len(name) > 255:
        errs.append(f"{rel}: team_name '{name}' is not [AREA]_[SUBGROUP] in upper case")
    expected = f"{team['area_code']}_{normalize(subgroup)}"
    if name != expected:
        errs.append(f"{rel}: team_name '{name}' should be '{expected}' for subgroup '{subgroup}'")
    if path.parent.name != name:
        errs.append(f"{rel}: file must be at teams/{name}/team.json")
    if len(team["purpose"]) > 2000:
        errs.append(f"{rel}: purpose is longer than 2000 characters")

    members = team["members"]
    if not isinstance(members, dict):
        errs.append(f"{rel}: members must be an object")
        return team
    extra = set(members) - set(SINGLES) - set(LISTS)
    if extra:
        errs.append(f"{rel}: unknown member roles {sorted(extra)}")
    everyone = set()
    for role in SINGLES:
        v = members.get(role)
        if not v:
            errs.append(f"{rel}: members.{role} is required")
        elif not email_ok(v):
            errs.append(f"{rel}: members.{role} '{v}' is not firstname_lastname@cargill.com")
        else:
            everyone.add(v)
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
            everyone.add(e)

    gh = team.get("github_usernames", {})
    if not isinstance(gh, dict):
        errs.append(f"{rel}: github_usernames must be an object of email -> username")
    else:
        for e, u in gh.items():
            if e not in everyone:
                errs.append(f"{rel}: github_usernames has '{e}', who is not a member of the team")
            if not isinstance(u, str) or not GH_USER.match(u):
                errs.append(f"{rel}: github_usernames['{e}'] '{u}' is not a valid GitHub username")
    return team


def check_product(path: Path, team: dict, errs: list):
    rel = path.relative_to(ROOT)
    p = load(path, errs)
    if p is None:
        return None
    extra = set(p) - PRODUCT_KEYS
    if extra:
        errs.append(f"{rel}: unknown fields {sorted(extra)}")
    for key in ("product_name", "team_name", "display_name", "description", "owner", "classification"):
        if not p.get(key):
            errs.append(f"{rel}: '{key}' is required")
            return None
    team_folder = path.parent.parent.parent.name
    name = p["product_name"]
    if not PRODUCT_NAME.match(name) or len(name) > 200:
        errs.append(f"{rel}: product_name '{name}' must be UPPER_SNAKE_CASE")
    if path.parent.name != name:
        errs.append(f"{rel}: file must be at teams/{team_folder}/products/{name}/product.json")
    if p["team_name"] != team_folder:
        errs.append(f"{rel}: team_name '{p['team_name']}' must be the owning team folder '{team_folder}'")
    full = p.get("full_name")
    if full and full != f"{team_folder}__{name}":
        errs.append(f"{rel}: full_name should be '{team_folder}__{name}'")
    if not email_ok(p["owner"]):
        errs.append(f"{rel}: owner '{p['owner']}' is not firstname_lastname@cargill.com")
    cls = p["classification"]
    if cls not in CLASSES:
        errs.append(f"{rel}: classification must be one of {sorted(CLASSES)}")
    if p.get("status") and p["status"] not in STATUSES:
        errs.append(f"{rel}: status must be one of {sorted(STATUSES)}")
    for k in ("source_systems", "output_ports", "consumers"):
        if k in p and not (isinstance(p[k], list) and all(isinstance(x, str) for x in p[k])):
            errs.append(f"{rel}: {k} must be a list of strings")
    if cls in NEEDS_APPROVAL:
        a = p.get("approval") or {}
        owner = (team or {}).get("members", {}).get("data_owner")
        if a.get("status") != "APPROVED":
            errs.append(f"{rel}: {cls} products need approval.status APPROVED before they merge")
        elif not owner or a.get("approved_by") != owner:
            errs.append(f"{rel}: {cls} products must be approved by the team's data owner ({owner})")
    return p


def main() -> int:
    errs: list = []
    area_file = ROOT / "area.json"
    if not area_file.exists():
        print("::error::area.json is missing at the repo root")
        return 1
    area = json.loads(area_file.read_text())["area_code"]
    if area not in AREAS:
        print(f"::error::area.json area_code must be one of {sorted(AREAS)}")
        return 1

    teams_dir = ROOT / "teams"
    team_ids, product_names, product_ids = {}, {}, {}
    n_teams = n_products = 0
    for d in sorted(x for x in teams_dir.iterdir() if x.is_dir()) if teams_dir.exists() else []:
        tf = d / "team.json"
        if not tf.exists():
            errs.append(f"teams/{d.name}: team.json is missing")
            continue
        n_teams += 1
        team = check_team(tf, area, errs)
        if team and team.get("team_id"):
            if team["team_id"] in team_ids:
                errs.append(f"duplicate team_id {team['team_id']}: {team_ids[team['team_id']]} and {d.name}")
            team_ids.setdefault(team["team_id"], d.name)
        for stray in d.glob("*.json"):
            if stray.name != "team.json":
                errs.append(f"{stray.relative_to(ROOT)}: only team.json belongs in a team folder")
        pdir = d / "products"
        for pd in sorted(x for x in pdir.iterdir() if x.is_dir()) if pdir.exists() else []:
            pf = pd / "product.json"
            if not pf.exists():
                errs.append(f"{pd.relative_to(ROOT)}: product.json is missing")
                continue
            n_products += 1
            p = check_product(pf, team, errs)
            if not p:
                continue
            key = f"{d.name}__{p['product_name']}"
            if key in product_names:
                errs.append(f"duplicate product {key}")
            product_names[key] = pf
            if p.get("product_id"):
                if p["product_id"] in product_ids:
                    errs.append(f"duplicate product_id {p['product_id']}")
                product_ids[p["product_id"]] = pf

    for e in errs:
        print(f"::error::{e}")
    print(f"[{area}] checked {n_teams} team(s), {n_products} product(s): {'FAILED' if errs else 'OK'}")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
