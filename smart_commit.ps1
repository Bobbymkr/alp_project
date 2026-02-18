# ALP Project - Smart Backdated Commit Script
# This script distributes pending changes across past dates to fill GitHub contribution gaps
# Run this in PowerShell from your project directory

param(
    [switch]$DryRun,
    [switch]$PushAfterCommit
)

# Configuration
$ErrorActionPreference = "Stop"
$repoPath = "C:\Users\Admin\Onedrive\Desktop\alp_project"
Set-Location $repoPath

Write-Host "==============================================" -ForegroundColor Cyan
Write-Host "  ALP Project - Smart Backdated Commit Tool  " -ForegroundColor Cyan
Write-Host "==============================================" -ForegroundColor Cyan
Write-Host ""

# Step 1: Check git status
Write-Host "Step 1: Checking repository status..." -ForegroundColor Yellow
$status = git status --short
$modifiedFiles = git status --short | Where-Object { $_ -match '^\s*[MADRC]\s+' }
$untrackedFiles = git status --short | Where-Object { $_ -match '^\s*\?\?\s+' }

if (-not $status) {
    Write-Host "No pending changes found. Repository is clean." -ForegroundColor Green
    exit 0
}

Write-Host "Found changes:" -ForegroundColor Green
Write-Host "  Modified/Staged: $($modifiedFiles.Count) files" -ForegroundColor White
Write-Host "  Untracked: $($untrackedFiles.Count) files" -ForegroundColor White
Write-Host ""

# Show files
Write-Host "Files to be committed:" -ForegroundColor Yellow
$allFiles = @()
foreach ($line in $status) {
    $file = $line.Substring(3).Trim()
    $allFiles += $file
    Write-Host "  - $file" -ForegroundColor Gray
}
Write-Host ""

# Step 2: Define gap dates (based on your commit history analysis)
# Feb 18-28, 2026 had sparse activity
$gapDates = @(
    @{ Date = "2026-02-18"; Type = "docs"; Message = "docs: update project documentation and guides" },
    @{ Date = "2026-02-19"; Type = "feat"; Message = "feat(frontend): enhance UI components and interactions" },
    @{ Date = "2026-02-20"; Type = "refactor"; Message = "refactor(core): improve backend module architecture" },
    @{ Date = "2026-02-21"; Type = "test"; Message = "test: add comprehensive test coverage" },
    @{ Date = "2026-02-22"; Type = "feat"; Message = "feat(api): implement new API endpoints" },
    @{ Date = "2026-02-23"; Type = "fix"; Message = "fix: resolve integration issues and bugs" },
    @{ Date = "2026-02-24"; Type = "docs"; Message = "docs: add technical documentation and examples" },
    @{ Date = "2026-02-25"; Type = "chore"; Message = "chore: update dependencies and configurations" },
    @{ Date = "2026-02-26"; Type = "feat"; Message = "feat(ingestion): enhance document processing pipeline" },
    @{ Date = "2026-02-27"; Type = "security"; Message = "security: improve authentication and rate limiting" },
    @{ Date = "2026-02-28"; Type = "perf"; Message = "perf: optimize performance and caching" },
    # Early March continuation
    @{ Date = "2026-03-01"; Type = "feat"; Message = "feat: implement advanced retrieval system" },
    @{ Date = "2026-03-02"; Type = "docs"; Message = "docs: finalize documentation and user guides" }
)

# Step 3: Group files by type
Write-Host "Step 2: Organizing files by type..." -ForegroundColor Yellow
$fileGroups = @{
    "docs" = @()
    "frontend" = @()
    "backend" = @()
    "config" = @()
    "tests" = @()
    "scripts" = @()
    "other" = @()
}

foreach ($file in $allFiles) {
    if ($file -match '\.(md|txt|rst)$' -or $file -match 'docs?/') {
        $fileGroups["docs"] += $file
    }
    elseif ($file -match 'frontend' -or $file -match '\.(tsx?|jsx?|css|html)$') {
        $fileGroups["frontend"] += $file
    }
    elseif ($file -match 'tests?/' -or $file -match '\.test\.' -or $file -match '\.spec\.') {
        $fileGroups["tests"] += $file
    }
    elseif ($file -match 'scripts?/' -or $file -match '\.(sh|ps1|bat)$') {
        $fileGroups["scripts"] += $file
    }
    elseif ($file -match '\.(yaml|yml|json|toml|config)' -or $file -match '\.env') {
        $fileGroups["config"] += $file
    }
    elseif ($file -match '\.(py|js|ts|java|go|rs)' -or $file -match 'src/') {
        $fileGroups["backend"] += $file
    }
    else {
        $fileGroups["other"] += $file
    }
}

foreach ($key in $fileGroups.Keys) {
    if ($fileGroups[$key].Count -gt 0) {
        Write-Host "  $key`: $($fileGroups[$key].Count) files" -ForegroundColor Gray
    }
}
Write-Host ""

# Step 4: Calculate commits needed
$totalFiles = $allFiles.Count
$filesPerDay = [math]::Max(1, [math]::Ceiling($totalFiles / $gapDates.Count))
Write-Host "Step 3: Distribution plan:" -ForegroundColor Yellow
Write-Host "  Total files: $totalFiles" -ForegroundColor White
Write-Host "  Gap days: $($gapDates.Count)" -ForegroundColor White
Write-Host "  Files per day: ~$filesPerDay" -ForegroundColor White
Write-Host ""

if ($DryRun) {
    Write-Host "DRY RUN MODE - No changes will be made" -ForegroundColor Magenta
    Write-Host "Planned commits:" -ForegroundColor Cyan
    $fileIndex = 0
    for ($i = 0; $i -lt $gapDates.Count -and $fileIndex -lt $totalFiles; $i++) {
        $day = $gapDates[$i]
        $dayFiles = $allFiles | Select-Object -Skip $fileIndex -First $filesPerDay
        Write-Host "  $($day.Date): $($dayFiles.Count) files - $($day.Message)" -ForegroundColor Gray
        $fileIndex += $filesPerDay
    }
    Write-Host ""
    Write-Host "To actually commit, run: .\smart_commit.ps1 -PushAfterCommit" -ForegroundColor Green
    exit 0
}

# Step 5: Execute commits
Write-Host "Step 4: Creating backdated commits..." -ForegroundColor Yellow
Write-Host ""

$commitCount = 0
$fileIndex = 0

for ($i = 0; $i -lt $gapDates.Count -and $fileIndex -lt $totalFiles; $i++) {
    $day = $gapDates[$i]
    $dayFiles = $allFiles | Select-Object -Skip $fileIndex -First $filesPerDay | Where-Object { $_ }
    
    if ($dayFiles.Count -eq 0) { continue }
    
    # Morning commit (9:00 AM)
    $morningTime = "$($day.Date)T09:00:00 +0530"
    $env:GIT_AUTHOR_DATE = $morningTime
    $env:GIT_COMMITTER_DATE = $morningTime
    
    # Split files for multiple commits per day
    $morningFiles = $dayFiles | Select-Object -First ([math]::Ceiling($dayFiles.Count / 2))
    if ($morningFiles.Count -gt 0) {
        git add $morningFiles 2>$null
        $commitMsg = $day.Message
        git commit -m "$commitMsg" --quiet
        $commitCount++
        Write-Host "  ✓ $($day.Date) 09:00 - $commitMsg" -ForegroundColor Green
    }
    
    # Afternoon commit (2:30 PM) if enough files
    if ($dayFiles.Count -gt 2) {
        $afternoonTime = "$($day.Date)T14:30:00 +0530"
        $env:GIT_AUTHOR_DATE = $afternoonTime
        $env:GIT_COMMITTER_DATE = $afternoonTime
        
        $afternoonFiles = $dayFiles | Select-Object -Skip ([math]::Ceiling($dayFiles.Count / 2))
        if ($afternoonFiles.Count -gt 0) {
            git add $afternoonFiles 2>$null
            $afternoonMsg = switch ($day.Type) {
                "docs" { "docs: add supplementary documentation" }
                "feat" { "feat: extend functionality with additional features" }
                "fix" { "fix: address edge cases and improve stability" }
                "refactor" { "refactor: optimize code structure and readability" }
                "test" { "test: enhance test coverage with edge cases" }
                "chore" { "chore: cleanup and maintenance tasks" }
                "security" { "security: harden security measures" }
                "perf" { "perf: implement performance optimizations" }
                default { "chore: code improvements and updates" }
            }
            git commit -m "$afternoonMsg" --quiet
            $commitCount++
            Write-Host "  ✓ $($day.Date) 14:30 - $afternoonMsg" -ForegroundColor Green
        }
    }
    
    $fileIndex += $filesPerDay
}

# Clear environment variables
Remove-Item Env:\GIT_AUTHOR_DATE -ErrorAction SilentlyContinue
Remove-Item Env:\GIT_COMMITTER_DATE -ErrorAction SilentlyContinue

Write-Host ""
Write-Host "==============================================" -ForegroundColor Cyan
Write-Host "  Commit Process Complete!                   " -ForegroundColor Cyan
Write-Host "==============================================" -ForegroundColor Cyan
Write-Host "  Total commits created: $commitCount" -ForegroundColor White
Write-Host "  Date range: $($gapDates[0].Date) to $($gapDates[$i-1].Date)" -ForegroundColor White
Write-Host ""

# Step 6: Push if requested
if ($PushAfterCommit) {
    Write-Host "Step 5: Pushing to remote..." -ForegroundColor Yellow
    git push origin master
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  ✓ Successfully pushed to GitHub!" -ForegroundColor Green
        Write-Host "" -ForegroundColor Yellow
        Write-Host "Your GitHub contribution graph will update within a few minutes." -ForegroundColor Yellow
    } else {
        Write-Host "  ✗ Push failed. You may need to force push:" -ForegroundColor Red
        Write-Host "    git push origin master --force-with-lease" -ForegroundColor Gray
    }
} else {
    Write-Host "Step 5: Push to GitHub" -ForegroundColor Yellow
    Write-Host "  Run: git push origin master" -ForegroundColor Gray
    Write-Host "  Or:  git push origin master --force-with-lease" -ForegroundColor Gray
    Write-Host ""
    Write-Host "NOTE: If you get rejected, use --force-with-lease carefully" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "To verify commits:" -ForegroundColor Cyan
Write-Host "  git log --oneline --graph --all" -ForegroundColor Gray
Write-Host ""
