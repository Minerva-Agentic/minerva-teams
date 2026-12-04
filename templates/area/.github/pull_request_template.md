## Change

- **Team:** `teams/<TEAM_NAME>/team.json`
- **Data product (if any):** `teams/<TEAM_NAME>/products/<PRODUCT_NAME>/product.json`
- **Change:** new team / members / purpose / new or changed data product / retire (delete the file)
- **Why:**

## Checklist

- [ ] Team folder = `team_name` = `AREA_CODE` + `_` + subgroup in upper case
- [ ] Every email is `firstname_lastname@cargill.com`
- [ ] Data Leader, Data Owner and Architect are filled in; at most 15 people per list role
- [ ] Product folder = `product_name` (UPPER_SNAKE_CASE); a product has exactly one owning team
- [ ] Confidential/Restricted products carry `approval.status: APPROVED` by the team's Data Owner
- [ ] `request_id` and `product_id` left empty (set only by the agent / Snowflake)

The team's GitHub team is requested as reviewer through CODEOWNERS. When this PR is merged, the change is written to Snowflake (`MINERVA_AGENTIC.TEAM_SETUP`) with `SOURCE = 'GITHUB'` and this PR's number and commit.
