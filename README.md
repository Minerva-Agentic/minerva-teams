# minerva-teams

The paper trail for Minerva data teams. Every team lives here as one JSON file, and every change to a team arrives as a pull request. The same teams are kept in Snowflake (`MINERVA_AGENTIC.TEAM_SETUP`), and the two can each be used to rebuild the other's history.

## Layout

```
teams/<AREA_CODE>/<TEAM_NAME>.json   one file per team
schema/team.schema.json              the file format
scripts/validate_teams.py            the rules, run on every PR
.github/workflows/validate-team.yml  validation + auto-merge for agent PRs
```

Area codes: `FOOD` (Food), `SPEC` (Specialized), `AGT` (Ag&Trade), `CORP` (Corporate Functions).

## Team file

```json
{
  "team_id": "",
  "team_name": "FOOD_SUPPLY_CHAIN_ANALYTICS",
  "area_code": "FOOD",
  "subgroup": "Supply Chain Analytics",
  "purpose": "Forecasting and supply chain reporting for Food.",
  "request_id": "",
  "source": "GITHUB",
  "members": {
    "data_leader": "jane_doe@cargill.com",
    "data_owner": "john_smith@cargill.com",
    "architect": "mary-kate_jones@cargill.com",
    "data_engineers": ["sam_lee@cargill.com"],
    "data_consumers": [],
    "data_analysts": []
  }
}
```

Rules: `team_name` is `[AREA_CODE]_[SUBGROUP]` in upper case with non-alphanumerics turned into `_`; emails are `firstname_lastname@cargill.com`; leader, owner and architect are required; at most 15 people in each list role.

## Two ways a team changes

**Agent path (form).** The Team Setup form in n8n saves the team to Snowflake, then opens a PR from an `agent/<request_id>` branch labeled `agent-created`, with `Request-Id` and `Team-Id` trailers in the commit. When `validate-teams` passes, the PR merges itself. On merge, n8n stamps the PR number, URL and commit onto the request in Snowflake.

**Human path (PR).** Edit or add a file under `teams/` on your own branch and open a PR. `validate-teams` must pass. A person reviews and merges. On merge, n8n writes the change to Snowflake with `SOURCE = 'GITHUB'`. Deleting a file retires the team (`IS_ACTIVE = FALSE`).

## Rebuilding lineage

- **From Git:** `git log --follow teams/<AREA>/<TEAM_NAME>.json` lists every change to a team; the PR for each commit holds the who and why.
- **From Snowflake:** `SELECT * FROM MINERVA_AGENTIC.TEAM_SETUP.V_TEAM_LINEAGE WHERE TEAM_ID = '...' ORDER BY EVENT_AT;` lists every event with its request, PR number and commit.

Run the checks locally with `python scripts/validate_teams.py`.
