[CmdletBinding()]
param(
    [string]$BranchName = "main",
    [string]$Owner = "harshjang",
    [string]$Repository = "FloodTwin-IITR"
)
$ErrorActionPreference = "Stop"
$RepoFullName = "$Owner/$Repository"
if (-not (Get-Command gh -ErrorAction SilentlyContinue)) { throw "Install GitHub CLI first: https://cli.github.com/" }
gh auth status
if ($LASTEXITCODE -ne 0) { throw "GitHub CLI is not authenticated." }
$CurrentUser = gh api user --jq .login
if ($LASTEXITCODE -ne 0 -or $CurrentUser -ne $Owner) { throw "Authenticate as repository owner '$Owner' before changing branch protection." }
$Protection = @{
    required_status_checks = $(if ($BranchName -eq "main") { @{ strict = $true; contexts = @("Validate initial proposal PR") } } else { $null })
    enforce_admins = $true
    required_pull_request_reviews = @{
        dismiss_stale_reviews = $true
        require_code_owner_reviews = $true
        required_approving_review_count = 1
    }
    restrictions = $null
    required_linear_history = $true
    allow_force_pushes = $false
    allow_deletions = $false
    required_conversation_resolution = $true
} | ConvertTo-Json -Depth 10
$Protection | gh api --method PUT "repos/$RepoFullName/branches/$BranchName/protection" --input - | Out-Null
if ($LASTEXITCODE -ne 0) {
    throw "Could not protect '$BranchName'. The repository may already exist but remain unprotected. Check that you have admin access and that the public repository and branch exist. Do not onboard contributors until this is corrected."
}
Write-Host "Branch '$BranchName' is protected. Verification:" -ForegroundColor Green
gh api "repos/$RepoFullName/branches/$BranchName/protection" --jq '{enforce_admins: .enforce_admins.enabled, approvals: .required_pull_request_reviews.required_approving_review_count, code_owner_reviews: .required_pull_request_reviews.require_code_owner_reviews, dismiss_stale_reviews: .required_pull_request_reviews.dismiss_stale_reviews, required_conversation_resolution: .required_conversation_resolution.enabled, required_linear_history: .required_linear_history.enabled, allow_force_pushes: .allow_force_pushes.enabled, allow_deletions: .allow_deletions.enabled}'
if ($LASTEXITCODE -ne 0) { throw "Protection write returned success, but verification failed." }
