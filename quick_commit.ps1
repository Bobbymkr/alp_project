# Quick Batch Commit Script - Maximum commits per run
param([int]$BatchSize = 200, [int]$CommitsPerRun = 999999)

$allFiles = git ls-files --others --exclude-standard
$totalFiles = ($allFiles | Measure-Object).Count

Write-Host "`n=== QUICK BATCH COMMIT ===" -ForegroundColor Cyan
Write-Host "Total untracked files: $totalFiles" -ForegroundColor Yellow
Write-Host "Batch size: $BatchSize files per commit" -ForegroundColor Yellow
Write-Host "Commits this run: $CommitsPerRun" -ForegroundColor Yellow

$commitCount = 0
$processedCount = 0

for ($i = 0; $i -lt $allFiles.Count; $i += $BatchSize) {
    if ($commitCount -ge $CommitsPerRun) {
        Write-Host "`nReached $CommitsPerRun commits limit" -ForegroundColor Yellow
        break
    }
    
    $batch = $allFiles[$i..[Math]::Min($i + $BatchSize - 1, $allFiles.Count - 1)]
    $commitCount++
    
    Write-Host "`n--- Commit $commitCount/$CommitsPerRun ---" -ForegroundColor Cyan
    Write-Host "Files: $($batch.Count)" -ForegroundColor White
    
    # Add files
    foreach ($file in $batch) {
        git add "$file" 2>&1 | Out-Null
    }
    
    # Commit
    $msg = "chore: add batch $commitCount ($($batch.Count) files)"
    git commit -m "$msg" 2>&1 | Out-Null
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "Committed successfully" -ForegroundColor Green
        $processedCount += $batch.Count
    } else {
        Write-Host "Commit failed" -ForegroundColor Red
    }
}

Write-Host "`n=== SUMMARY ===" -ForegroundColor Green
Write-Host "Commits made: $commitCount" -ForegroundColor Yellow
Write-Host "Files committed: $processedCount" -ForegroundColor Yellow

if ($commitCount -gt 0) {
    Write-Host "`nPushing to GitHub..." -ForegroundColor Cyan
    git push origin master
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "Successfully pushed to GitHub!" -ForegroundColor Green
    } else {
        Write-Host "Push failed - run 'git push origin master' manually" -ForegroundColor Red
    }
}

$remaining = $totalFiles - $processedCount
if ($remaining -gt 0) {
    $runsNeeded = [Math]::Ceiling($remaining / ($BatchSize * $CommitsPerRun))
    Write-Host "`nRemaining files: $remaining (~$runsNeeded more runs needed)" -ForegroundColor Magenta
    Write-Host "Run this script again to continue" -ForegroundColor Cyan
} else {
    Write-Host "`nALL FILES COMMITTED!" -ForegroundColor Green
}
