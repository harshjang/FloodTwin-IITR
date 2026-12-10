[CmdletBinding()]
param([string]$Owner = "harshjang", [string]$Repository = "FloodTwin-IITR")
$ErrorActionPreference = "Stop"
$RepoFullName = "$Owner/$Repository"
if (-not (Get-Command gh -ErrorAction SilentlyContinue)) { throw "Install GitHub CLI first: https://cli.github.com/" }
Write-Host "Repository settings:"
gh api "repos/$RepoFullName" --jq '{full_name,private,default_branch,has_issues,has_projects,has_wiki,allow_forking,allow_squash_merge,allow_merge_commit,allow_rebase_merge,delete_branch_on_merge}'
if ($LASTEXITCODE -ne 0) { throw "Could not read repository settings." }
Write-Host "`nMain branch protection:"
gh api "repos/$RepoFullName/branches/main/protection" --jq '{required_status_checks: .required_status_checks.contexts, status_checks_strict: .required_status_checks.strict, enforce_admins: .enforce_admins.enabled, approvals: .required_pull_request_reviews.required_approving_review_count, code_owner_reviews: .required_pull_request_reviews.require_code_owner_reviews, dismiss_stale_reviews: .required_pull_request_reviews.dismiss_stale_reviews, required_conversation_resolution: .required_conversation_resolution.enabled, required_linear_history: .required_linear_history.enabled, allow_force_pushes: .allow_force_pushes.enabled, allow_deletions: .allow_deletions.enabled}'
if ($LASTEXITCODE -ne 0) { throw "Branch protection could not be read. Treat main as unprotected until you fix this." }
