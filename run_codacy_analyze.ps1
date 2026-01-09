# run_codacy_analyze.ps1
# Usage: Run this script after extracting Codacy CLI into your project folder
# Expects Codacy CLI to be already extracted (not downloaded)

$ErrorActionPreference = 'Stop'

# === Config ===
$RepoRoot = 'C:\Users\Admin\OneDrive\Desktop\alp_project'
$FileToAnalyze = Join-Path $RepoRoot 'main.py'

Write-Host "Repo root: $RepoRoot"
Write-Host "Target file: $FileToAnalyze"
Write-Host ''

# === Unblock all files in case Windows blocked them ===
Write-Host "Unblocking files..."
Get-ChildItem -Path $RepoRoot -Recurse -File -ErrorAction SilentlyContinue | 
    ForEach-Object { Unblock-File -Path $_.FullName -ErrorAction SilentlyContinue }

# === Find Codacy CLI executable (exe, jar, bat, sh) ===
Write-Host "Searching for Codacy CLI in project folder..."
$cliFile = Get-ChildItem -Path $RepoRoot -Recurse -File -ErrorAction SilentlyContinue |
    Where-Object { $_.Name -match 'codacy' -and ($_.Extension -match 'exe|bat|cmd|jar|sh') } |
    Sort-Object Length |
    Select-Object -First 1

if (-not $cliFile) {
    Write-Host "Not found in project. Searching Desktop folder..."
    $cliFile = Get-ChildItem -Path 'C:\Users\Admin\OneDrive\Desktop' -Recurse -File -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -match 'codacy' -and ($_.Extension -match 'exe|bat|cmd|jar|sh') } |
        Sort-Object Length |
        Select-Object -First 1
    
    if (-not $cliFile) {
        Write-Error "Could not find Codacy CLI executable. List folders manually:"
        Get-ChildItem -Path $RepoRoot | Select-Object Name, PSIsContainer
        Get-ChildItem -Path 'C:\Users\Admin\OneDrive\Desktop' | Select-Object Name, PSIsContainer
        Exit 1
    }
}

$cliPath = $cliFile.FullName
Write-Host "Found CLI: $cliPath"
Write-Host ''

# === Show CLI help (to verify it works and see flags) ===
Write-Host "=== Showing CLI help ==="
Write-Host ''

if ($cliPath -match '\.jar$') {
    java -jar $cliPath --help
} else {
    & $cliPath --help
}

Write-Host ''
Write-Host "=== Running analyze on main.py ==="
Write-Host ''

# === Try analyze with multiple common flag combinations ===
$attempts = @(
    @{ Args = @('analyze','--rootPath', $RepoRoot, '--file', $FileToAnalyze) ; Desc='--rootPath / --file' },
    @{ Args = @('analyze','--root', $RepoRoot, '--file', $FileToAnalyze) ; Desc='--root / --file' },
    @{ Args = @('analyze','--rootPath', $RepoRoot, '--files', $FileToAnalyze) ; Desc='--rootPath / --files' },
    @{ Args = @('analyze','--root', $RepoRoot, '--files', $FileToAnalyze) ; Desc='--root / --files' }
)

$success = $false
foreach ($a in $attempts) {
    Write-Host "Attempting: $($a.Desc)"
    try {
        if ($cliPath -match '\.jar$') {
            java -jar $cliPath @($a.Args)
        } else {
            & $cliPath @($a.Args)
        }
        $exit = $LASTEXITCODE
        if ($exit -eq 0 -or $exit -eq $null) {
            Write-Host "[SUCCESS] Analyze completed with: $($a.Desc)"
            $success = $true
            break
        } else {
            Write-Warning "Exit code $exit for: $($a.Desc)"
        }
    } catch {
        Write-Warning "Failed: $_"
    }
    Write-Host ''
}

if (-not $success) {
    Write-Warning "All analyze attempts completed (check output above for results)."
}

Write-Host ''
Write-Host "Done."
