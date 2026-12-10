# Repository setup and protection

## Intended remote

- Owner: `harshjang`
- Repository: `FloodTwin-IITR`
- URL: `https://github.com/harshjang/FloodTwin-IITR`
- Visibility: **Public**
- Default branch: `main`
- Issues: enabled
- Projects / Wiki: disabled initially
- Forking: enabled
- Merge strategy: squash only; delete merged branches
- Branch protection: require PR, one approval, code-owner review, stale-review dismissal, resolved conversations, linear history, and administrator enforcement

## Public-repository safety

The repository is intentionally public to support open academic collaboration. Public visibility is appropriate only for material approved for public release. Before publishing or adding any file, check: institutional / department permissions; project and sponsor terms; third-party licences; data redistribution rights; privacy; and whether the file reveals sensitive infrastructure or security information.

Do not commit API keys, passwords, tokens, private keys, `.env` files, database dumps, personal information, restricted institutional records, non-redistributable datasets, or sensitive infrastructure details. Large or licensed geospatial datasets belong in approved storage; track provenance and permitted access in dataset manifests instead. The `data/` raw and processed directories are ignored by Git by default. See [`../SECURITY.md`](../SECURITY.md), [`../data/README.md`](../data/README.md), and [`IP_AND_LICENSE.md`](IP_AND_LICENSE.md).

**Public does not mean open-source.** This scaffold deliberately has no `LICENSE` file. Until project leads approve a licence, default copyright applies and users should not assume they have permission to reuse or redistribute the code.

## One-time setup on Windows

Prerequisites: Git for Windows, GitHub CLI (`gh`), and an authenticated GitHub CLI session with permission to create repositories and administer repository settings.

1. Extract this project folder.
2. Open PowerShell in the `FloodTwin-IITR` folder.
3. Run:

   ```powershell
   gh auth status
   .\scripts\Initialize-FloodTwinIITR.ps1
   ```

The script checks that the authenticated GitHub user is `harshjang`, refuses to overwrite an existing repository, initializes `main`, creates a **public** repository, pushes the initial commit, applies the selected repository options, applies branch protection, and reads the settings back for verification.

## Settings applied by the script

### Repository

- Public visibility
- Issues enabled
- Projects and Wiki disabled initially
- Public forking enabled
- Squash merge enabled; merge commits and rebase merging disabled
- Delete branch on merge enabled

### `main` branch

- Pull request required before merging
- One approving review required
- Code-owner approval required (`.github/CODEOWNERS` assigns `@harshjang`)
- Stale approvals dismissed on new commits
- Conversation resolution required
- Linear history required
- Administrators are also subject to the rule
- Force pushes and branch deletion disabled
- The required GitHub Actions check `Validate initial proposal PR` must pass before merging. It enforces README-only changes for PRs titled `[Initial Proposal]` targeting `main`, and passes without that restriction for other PRs. This governance check is not a substitute for application tests or scientific model validation.
- Mentor-created personal branches receive the same PR / approval rules through `New-ContributorBranch.ps1`

## Verification

Run:

```powershell
.\scripts\Verify-RepositorySettings.ps1
```

After a contributor's first proposal is reviewed, create and protect their personal branch with:

```powershell
.\scripts\New-ContributorBranch.ps1 -Username <github-username>
```

The script prints repository visibility, feature / merge settings, and branch protection. Treat a failed protection read as **not protected** until corrected and re-verified.

## Public contributor onboarding

Anyone may clone or fork the public repository and submit pull requests. Keep write and administrative permissions limited to trusted maintainers; ordinary contributors should work from forks. Mentors should create personal branches only after reviewing an initial README-only proposal PR. See [`../CONTRIBUTING.md`](../CONTRIBUTING.md) and [`mentor-playbook.md`](mentor-playbook.md).
