# Live repository status

**Canonical repository:** https://github.com/harshjang/FloodTwin-IITR  
**Owner:** `harshjang`  
**Visibility:** Public  
**Created:** 10 December 2026  
**Default branch:** `main`

## Verified remote state

- The initial 35-file governance and project scaffold has been committed and pushed.
- GitHub reports the `main` branch as **protected**.
- Issues are enabled; Projects and Wiki are disabled.
- Squash merging is enabled; merge commits and rebase merging are disabled.
- Automatic deletion of merged head branches is enabled.
- The initial commit author uses GitHub's noreply email address.
- The maintainer personal branch `harshjang` has been created from `main`. It is currently **not protected**.

The connected GitHub integration can confirm that `main` reports as protected, but cannot read the full branch-protection configuration. At last inspection, required status checks were not yet enforced. After the updated protection script is merged and run, use `.\\scripts\\Verify-RepositorySettings.ps1` in PowerShell to verify the `Validate initial proposal PR` status check, required approvals, CODEOWNERS review, conversation resolution, linear history, and force-push / deletion restrictions.

## Contributor onboarding status

- [x] Public canonical repository created.
- [x] Initial scaffold pushed.
- [x] `main` protection enabled.
- [x] Maintainer branch `harshjang` created.
- [ ] First real contributor README-only proposal PR reviewed.
- [ ] First contributor's personal branch provisioned and protected.
- [ ] Feature PR against a contributor personal branch completed.
- [ ] Project brief, study area, datasets, methods, and validation plan approved.

## Important distinction

This repository currently contains the **governance scaffold**, not a validated flood-modelling application. No study-area-specific dataset, model, prediction, or official flood warning is included. The project scope and implementation choices must be confirmed against the approved project brief before development is treated as final.

## Public-repository safeguards

Do not commit credentials, API keys, private user information, restricted / licensed datasets, or sensitive infrastructure details. Confirm redistribution rights before publishing data, maps, screenshots, or generated outputs. No open-source licence has been selected yet; public visibility alone does not grant reuse rights.
