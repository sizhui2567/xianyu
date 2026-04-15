param(
    [switch]$VerboseMode
)

$ErrorActionPreference = "Stop"

function Write-Info([string]$Message) {
    Write-Host "[INFO] $Message" -ForegroundColor Cyan
}

function Write-Warn([string]$Message) {
    Write-Host "[WARN] $Message" -ForegroundColor Yellow
}

function Write-Ok([string]$Message) {
    Write-Host "[OK]   $Message" -ForegroundColor Green
}

$repoRoot = (git rev-parse --show-toplevel).Trim()
if (-not $repoRoot) {
    throw "Unable to locate git repository root."
}

Push-Location $repoRoot
try {
    $hasRisk = $false

    Write-Info "Running privacy pre-publish checks..."

    # 1) Tracked high-risk artifacts
    $riskyFilePattern = '(^__.*\.(js|html|png|txt)$)|(^data/)|(\.db$)|(\.sqlite$)|(\.sqlite3$)|(^logs/)'
    $trackedRiskyFiles = git ls-files | Where-Object { $_ -match $riskyFilePattern }
    if ($trackedRiskyFiles) {
        $hasRisk = $true
        Write-Warn "Tracked high-risk files detected (consider: git rm --cached):"
        $trackedRiskyFiles | ForEach-Object { Write-Host "  - $_" }
    } else {
        Write-Ok "No tracked high-risk files found."
    }

    # 2) Potential hardcoded credentials
    $grepCommonArgs = @("--no-pager", "grep", "-n", "-I", "-E")
    $excludePaths = @(
        ":(exclude)static/lib/**",
        ":(exclude)playwright/**",
        ":(exclude)archive/**",
        ":(exclude)docs/analysis/**"
    )

    $secretRegex = 'ghp_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{16,}|AIza[0-9A-Za-z_-]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN (RSA|OPENSSH|EC|DSA) PRIVATE KEY-----'
    # Match cookie-like keys only when the value looks non-masked.
    $cookieRegex = '(_m_h5_tk|_m_h5_tk_enc|cookie2|sgcookie|cna|x5sec|x5secdata)=([A-Za-z0-9%._-]{6,})'

    $secretCmd = $grepCommonArgs + @($secretRegex, "--", ".") + $excludePaths
    $secretHits = & git @secretCmd
    $secretExitCode = $LASTEXITCODE
    if ($secretExitCode -eq 0 -and $secretHits) {
        $hasRisk = $true
        Write-Warn "Potential hardcoded secrets found:"
        $secretHits | ForEach-Object { Write-Host "  - $_" }
    } else {
        Write-Ok "No obvious hardcoded secrets found."
    }

    $cookieCmd = $grepCommonArgs + @($cookieRegex, "--", ".") + $excludePaths
    $cookieHits = & git @cookieCmd
    $cookieExitCode = $LASTEXITCODE
    if ($cookieExitCode -eq 0 -and $cookieHits) {
        $hasRisk = $true
        Write-Warn "Potential raw cookie/session values found:"
        $cookieHits | ForEach-Object { Write-Host "  - $_" }
    } else {
        Write-Ok "No obvious raw cookie/session values found."
    }

    if ($VerboseMode) {
        Write-Info "Current git status:"
        git status --short
    }

    if ($hasRisk) {
        Write-Host ""
        Write-Warn "Check failed: potential privacy risks detected."
        exit 1
    }

    Write-Host ""
    Write-Ok "Check passed: no obvious privacy leak patterns detected."
    exit 0
}
finally {
    Pop-Location
}
