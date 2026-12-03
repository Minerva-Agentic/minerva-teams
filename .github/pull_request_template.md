## Team change

- **Team:** `teams/<AREA>/<TEAM_NAME>.json`
- **Change:** new team / add or remove members / change purpose / rename / retire (delete file)
- **Why:**

## Checklist

- [ ] File is at `teams/<AREA_CODE>/<TEAM_NAME>.json` and `team_name` = `AREA_CODE` + `_` + subgroup in upper case
- [ ] Every email is `firstname_lastname@cargill.com`
- [ ] Data Leader, Data Owner and Architect are filled in
- [ ] No more than 15 people per list role
- [ ] `request_id` left empty (it is set only by the agent)

When this PR is merged, the change is written to Snowflake (`MINERVA_AGENTIC.TEAM_SETUP`) with `SOURCE = 'GITHUB'` and this PR's number and commit.
