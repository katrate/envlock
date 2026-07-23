<#
.SYNOPSIS
    Installs the envlock CLI via pip from GitHub.
.DESCRIPTION
    Checks that Python 3.8+ is available, installs envlock from the
    GitHub repo, and ensures the pip Scripts directory is on the user
    PATH so `envlock` works from any terminal.
.EXAMPLE
    irm https://raw.githubusercontent.com/katrate/envlock/master/scripts/install.ps1 | iex
#>

$Repo = "katrate/envlock"
$Package = "envlock"
$PipUrl = "git+https://github.com/${Repo}.git"

$MinMajor = 3
$MinMinor = 8

# Check Python version
Write-Host "==> Checking Python..." -ForegroundColor Yellow
try {
    $PyVersion = & python --version 2>&1
    if ($PyVersion -match "Python (\d+)\.(\d+)") {
        $Major = [int]$Matches[1]
        $Minor = [int]$Matches[2]
        if ($Major -gt $MinMajor -or ($Major -eq $MinMajor -and $Minor -ge $MinMinor)) {
            Write-Host "  Python $Major.$Minor found" -ForegroundColor Green
        } else {
            Write-Host "  Python $Major.$Minor found, but envlock requires >=$MinMajor.$MinMinor" -ForegroundColor Red
            exit 1
        }
    } else {
        Write-Host "  Could not parse Python version" -ForegroundColor Red
        exit 1
    }
} catch {
    Write-Host "  Python is not installed. Install Python 3.8+ from https://python.org" -ForegroundColor Red
    exit 1
}

# Install envlock
Write-Host "==> Installing envlock from GitHub..." -ForegroundColor Yellow
& pip install --upgrade $PipUrl 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "  Installation failed" -ForegroundColor Red
    exit 1
}
Write-Host "  Package installed successfully" -ForegroundColor Green

# Find the Scripts folder where pip installed envlock.exe
$ScriptsDir = $null

# Try the user-site Scripts directory first (most common for pip install --user / default pip)
$UserSite = & python -c "import site; print(site.USER_BASE)" 2>&1
if ($UserSite -and (Test-Path $UserSite)) {
    $Candidate = Join-Path $UserSite "Scripts"
    if (Test-Path (Join-Path $Candidate "envlock.exe")) {
        $ScriptsDir = $Candidate
    }
}

# Fallback: system Python Scripts (when running in an admin prompt or venv)
if (-not $ScriptsDir) {
    $Prefix = & python -c "import sys; print(sys.prefix)" 2>&1
    $Candidate = Join-Path $Prefix "Scripts"
    if (Test-Path (Join-Path $Candidate "envlock.exe")) {
        $ScriptsDir = $Candidate
    }
}

# Fallback: check pip show for the actual location
if (-not $ScriptsDir) {
    $Location = & pip show $Package 2>&1 | Select-String "Location:"
    if ($Location) {
        $SitePkgs = ($Location -replace "Location: ", "").Trim()
        $Candidate = (Get-Item $SitePkgs).Parent.FullName
        $ScriptsCandidate = Join-Path $Candidate "Scripts"
        if (Test-Path (Join-Path $ScriptsCandidate "envlock.exe")) {
            $ScriptsDir = $ScriptsCandidate
        }
    }
}

if (-not $ScriptsDir) {
    Write-Host "  Could not locate envlock.exe - check manually if it is in your PATH" -ForegroundColor Yellow
    exit 0
}

Write-Host "  Found envlock.exe in $ScriptsDir" -ForegroundColor Green

# Add Scripts directory to user PATH if not already there
$UserPath = [Environment]::GetEnvironmentVariable("PATH", "User")
$UserPaths = $UserPath -split ";" | ForEach-Object { $_.TrimEnd("\") }
$NormalizedScriptsDir = $ScriptsDir.TrimEnd("\")

if ($UserPaths -notcontains $NormalizedScriptsDir) {
    $NewPath = $UserPath.TrimEnd(";") + ";" + $ScriptsDir
    [Environment]::SetEnvironmentVariable("PATH", $NewPath, "User")
    $env:PATH = $env:PATH + ";" + $ScriptsDir
    Write-Host "  NOTE: Added ${ScriptsDir} to your user PATH." -ForegroundColor Cyan
    Write-Host "  You may need to restart your terminal for it to take effect." -ForegroundColor Cyan
} else {
    Write-Host "  ${ScriptsDir} is already on your PATH" -ForegroundColor Cyan
}

Write-Host ""
Write-Host "  OK envlock installed successfully!" -ForegroundColor Green
Write-Host ""
Write-Host "  Run 'envlock --help' to get started" -ForegroundColor Green
