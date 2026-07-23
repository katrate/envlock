<#
.SYNOPSIS
    Uninstalls envlock CLI and cleans up PATH.
.DESCRIPTION
    Removes the envlock package via pip, removes the pip Scripts directory
    from the user PATH, and cleans up any leftover files.
.EXAMPLE
    irm https://raw.githubusercontent.com/katrate/envlock/master/scripts/uninstall.ps1 | iex
#>

$Package = "envlock"

Write-Host "==> Uninstalling envlock package..." -ForegroundColor Yellow
$Result = & pip uninstall $Package -y 2>&1
Write-Host $Result

# Find the Scripts folder that had envlock installed
$ScriptsDir = $null

$UserSite = & python -c "import site; print(site.USER_BASE)" 2>&1
if ($UserSite -and (Test-Path $UserSite)) {
    $Candidate = Join-Path $UserSite "Scripts"
    if (Test-Path (Join-Path $Candidate "envlock.exe")) {
        $ScriptsDir = $Candidate
        Remove-Item (Join-Path $Candidate "envlock.exe") -Force -ErrorAction SilentlyContinue
    }
}

$Prefix = & python -c "import sys; print(sys.prefix)" 2>&1
$Candidate = Join-Path $Prefix "Scripts"
if (Test-Path (Join-Path $Candidate "envlock.exe")) {
    $ScriptsDir = $Candidate
    Remove-Item (Join-Path $Candidate "envlock.exe") -Force -ErrorAction SilentlyContinue
}

# Remove from user PATH
$UserPath = [Environment]::GetEnvironmentVariable("PATH", "User")
$UserPaths = $UserPath -split ";" | ForEach-Object { $_.TrimEnd("\") }

$NewPaths = @()
$FoundPath = $false
foreach ($Path in $UserPaths) {
    if ($Path -ne "envlock" -and $Path -notlike "*envlock*") {
        $NewPaths += $Path
    } else {
        $FoundPath = $true
        Write-Host "  Removing from PATH: $Path" -ForegroundColor Cyan
    }
}

if ($FoundPath) {
    $NewPath = $NewPaths -join ";"
    [Environment]::SetEnvironmentVariable("PATH", $NewPath, "User")
    $env:PATH = $NewPaths -join ";"
    Write-Host "  NOTE: Cleaned envlock entries from your user PATH." -ForegroundColor Cyan
    Write-Host "  You may need to restart your terminal for it to take effect." -ForegroundColor Cyan
}

Write-Host ""
Write-Host "  OK envlock has been uninstalled." -ForegroundColor Green
