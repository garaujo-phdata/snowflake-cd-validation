# Next steps for snowflake-cd-validation

This project was generated and validated **locally**. Nothing has been published, configured or deployed by the generator. Each step below needs its own explicit approval from the people responsible; approval of one does not cover the next.

| Gate | Operation | Status |
|---|---|---|
| G1 | Generate files locally | Done (approved by the developer) |
| G2 | Create the remote GitHub repository and push | Pending: needs explicit approval |
| G3 | Configure credentials, GitHub Environments and identity federation | Not done. Manual, see below |
| G4 | Deploy, run and clean up in a real environment | Not done. Manual, see below |

## Maturity

Source template CI-validated: yes. Generated project locally validated: checked by the scaffold skill after generation (result reported there, not recorded here). Generated project GitHub CI-validated: NO (not until its own first CI run passes on GitHub). Deployment tested: NO. Never deployed to a Snowflake account; the OIDC setup follows the official docs but is untested. Snowflake Scripting blocks (EXECUTE IMMEDIATE $$ ... $$) are not parsed by CI; only a server-side run tests them.

Until a deployment has been run end to end, treat the deployment workflow as untested.

## G3: credentials, Environments and identity federation

Create GitHub Environments (with required reviewers, deployment branches restricted to `main`):

- `snowflake-demo`
- `snowflake-demo-cleanup`

Each Environment needs these variables (not secrets): `SNOWFLAKE_ACCOUNT`, `SNOWFLAKE_USER`, `SNOWFLAKE_ROLE`, `SNOWFLAKE_WAREHOUSE`, `SNOWFLAKE_DATABASE`, `SNOWFLAKE_SCHEMA`.

The platform-side identity (service principal or user with federation) and its permissions are created by an administrator. Follow the platform README, and confirm the real OIDC subject (and, for Databricks, the token audience) before creating any federation policy or user. Never commit tokens or keys.

## G4: first deployment

Follow the deploy, verify and cleanup sections of [snowflake/README.md](snowflake/README.md). Run the deploy workflow from `main` after the Environment reviewers approve. Cleanup is a separate, separately approved run.

## Production and multi-environment

This project deliberately has **no production target**. DEV/UAT/PROD support needs, at least: separate identities and credentials per environment, separate approvers, promotion of the same reviewed commit between environments, environment-scoped permissions, and rollback and audit expectations. These are not generated here; decide them with the owning team (see the "CI vs CD, and DEV / UAT / PROD governance" section of the decision matrix).
