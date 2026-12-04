# minerva-teams — control repo

The shared rules for Minerva. Teams and data products no longer live here; they live in one repo per area:

| Area | Code | Repo |
|---|---|---|
| Food | `FOOD` | [minerva-food](https://github.com/Minerva-Agentic/minerva-food) |
| Specialized | `SPEC` | [minerva-spec](https://github.com/Minerva-Agentic/minerva-spec) |
| Ag&Trade | `AGT` | [minerva-agt](https://github.com/Minerva-Agentic/minerva-agt) |
| Corporate Functions | `CORP` | [minerva-corp](https://github.com/Minerva-Agentic/minerva-corp) |

## What is here

```
schema/team.schema.json          team.json format (teams/<TEAM_NAME>/team.json)
schema/product.schema.json       product.json format (teams/<TEAM_NAME>/products/<PRODUCT>/product.json)
scripts/validate_minerva.py      the rules, run on every PR in every area repo
templates/area/                  workflow + PR template copied into each area repo
config/areas.json                area code -> repo
config/test_emails.json          test-only addresses allowed outside the Cargill email rule
```

Area repos carry a managed copy of the validator, schemas and test list in `.minerva/`. Change the rules here, then re-sync the copies to all four area repos in one PR each.

## Rules in short

- Team folder = `team_name` = `AREA_CODE` + `_` + subgroup in upper case (non-alphanumerics → `_`).
- Emails are `firstname_lastname@cargill.com`; leader, owner and architect required; at most 15 per list role.
- `github_usernames` (optional) maps member emails to GitHub logins for the team's GitHub team.
- A data product has exactly one owning team; its folder = `product_name` (UPPER_SNAKE_CASE) = Snowflake schema.
- Confidential and Restricted products need `approval.status: APPROVED` by the team's Data Owner.

History before the split (teams under `teams/<AREA>/`) stays in this repo's Git history.
