# Auto Commit Manager - Daily GitHub Upload System
param(
    [int]$CommitsPerDay = 12,
    [switch]$DryRun,
    [switch]$Status
)

$ErrorActionPreference = "Continue"
$ProgressFile = "commit_progress.json"
$LogFile = "commit_log.txt"

function Write-Log {
    param($Message, $Color = "White")
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    $logMessage = "[$timestamp] $Message"
    Write-Host $logMessage -ForegroundColor $Color
    Add-Content -Path $LogFile -Value $logMessage
}

function Get-Progress {
    if (Test-Path $ProgressFile) {
        return Get-Content $ProgressFile | ConvertFrom-Json
    }
    return @{
        ProcessedFiles = @()
        TotalCommits = 0
        LastCommitDate = ""
    }
}

function Save-Progress {
    param($Progress)
    $Progress | ConvertTo-Json | Set-Content $ProgressFile
}

function Get-CommitGroups {
    Write-Log "Analyzing untracked files..." "Cyan"
    
    $allFiles = git ls-files --others --exclude-standard
    $totalFiles = ($allFiles | Measure-Object).Count
    
    Write-Log "Found $totalFiles untracked files" "Yellow"
    
    # Simple grouping by top-level directory
    $groups = @{}
    
    foreach ($file in $allFiles) {
        $parts = $file.Split('/', [StringSplitOptions]::RemoveEmptyEntries)
        
        # Determine commit group
        if ($parts.Count -eq 0) { continue }
        
        $topDir = $parts[0]
        $subDir = if ($parts.Count -gt 1) { $parts[1] } else { "" }
        
        $groupKey = switch ($topDir) {
            "frontend-v2" { 
                if ($subDir -eq "src") { "feat(frontend-v2): add source code" }
                elseif ($subDir -eq "public") { "feat(frontend-v2): add public assets" }
                elseif ($subDir -eq "tests") { "test(frontend-v2): add test suite" }
                else { "feat(frontend-v2): add configuration" }
            }
            "src" {
                if ($subDir -eq "components") { "feat(src): add components" }
                elseif ($subDir -eq "core") { "feat(src): add core modules" }
                elseif ($subDir -eq "personas") { "feat(src): add personas" }
                elseif ($subDir -eq "ingestion") { "feat(src): add ingestion system" }
                elseif ($subDir -eq "utils") { "feat(src): add utilities" }
                else { "feat(src): add source files" }
            }
            "docs" { "docs: add project documentation" }
            "scripts" { "build: add utility scripts" }
            "tests" { "test: add test suite" }
            "api" { "feat(api): add API modules" }
            "frontend" { "feat(frontend): add legacy frontend" }
            default { "chore: add root files" }
        }
        
        if (-not $groups.ContainsKey($groupKey)) {
            $groups[$groupKey] = @()
        }
        $groups[$groupKey] += $file
    }
    
    return @{
        Groups = $groups
        TotalFiles = $totalFiles
    }
}

function Show-Status {
    $progress = Get-Progress
    $result = Get-CommitGroups
    
    Write-Log "`n=== AUTO COMMIT MANAGER STATUS ===" "Cyan"
    Write-Log "Total untracked files: $($result.TotalFiles)" "Yellow"
    Write-Log "Processed files: $($progress.ProcessedFiles.Count)" "Green"
    Write-Log "Remaining files: $($result.TotalFiles - $progress.ProcessedFiles.Count)" "Yellow"
    Write-Log "Total commits made: $($progress.TotalCommits)" "Cyan"
    Write-Log "Commit groups found: $($result.Groups.Count)" "Yellow"
    
    $estimatedDays = [Math]::Ceiling($result.Groups.Count / $CommitsPerDay)
    Write-Log "Estimated days to complete: $estimatedDays" "Magenta"
    
    Write-Log "`nCommit groups:" "Cyan"
    $counter = 1
    foreach ($group in $result.Groups.GetEnumerator()) {
        Write-Log "  $counter. $($group.Key) - $($group.Value.Count) files" "White"
        $counter++
    }
}

function Start-CommitProcess {
    param([bool]$IsDryRun)
    
    Write-Log "`n=== STARTING COMMIT PROCESS ===" "Green"
    Write-Log "Dry Run Mode: $IsDryRun" "Yellow"
    Write-Log "Commits per run: $CommitsPerDay" "Yellow"
    
    $progress = Get-Progress
    $result = Get-CommitGroups
    
    $commitsThisRun = 0
    
    foreach ($group in $result.Groups.GetEnumerator()) {
        if ($commitsThisRun -ge $CommitsPerDay) {
            Write-Log "`nReached limit of $CommitsPerDay commits" "Yellow"
            break
        }
        
        $commitMessage = $group.Key
        $files = $group.Value
        
        Write-Log "`n--- Commit $($commitsThisRun + 1)/$CommitsPerDay ---" "Cyan"
        Write-Log "Message: $commitMessage" "White"
        Write-Log "Files: $($files.Count)" "Yellow"
        
        if (-not $IsDryRun) {
            try {
                # Add all files in this group
                foreach ($f in $files) {
                    git add "$f" 2>&1 | Out-Null
                }
                
                # Check if there's anything to commit
                $status = git status --short
                if (-not $status) {
                    Write-Log "No changes to commit (already staged)" "Yellow"
                    continue
                }
                
                # Commit
                git commit -m "$commitMessage" 2>&1 | Out-Null
                
                if ($LASTEXITCODE -eq 0) {
                    Write-Log "Committed successfully" "Green"
                    
                    # Update progress
                    $progress.ProcessedFiles += $files
                    $progress.TotalCommits++
                    $commitsThisRun++
                    
                    Save-Progress $progress
                } else {
                    Write-Log "Commit failed with exit code $LASTEXITCODE" "Red"
                }
                
            } catch {
                Write-Log "Error: $_" "Red"
            }
        } else {
            Write-Log "  [DRY RUN] Would commit $($files.Count) files" "Gray"
            $commitsThisRun++
        }
    }
    
    Write-Log "`n=== COMMIT SUMMARY ===" "Green"
    Write-Log "Commits completed: $commitsThisRun" "Yellow"
    Write-Log "Total files processed: $($progress.ProcessedFiles.Count)" "Cyan"
    
    if (-not $IsDryRun -and $commitsThisRun -gt 0) {
        Write-Log "`nPushing to GitHub..." "Cyan"
        try {
            $pushResult = git push origin master 2>&1
            if ($LASTEXITCODE -eq 0) {
                Write-Log "Successfully pushed $commitsThisRun commits to GitHub" "Green"
            } else {
                Write-Log "Push result: $pushResult" "Yellow"
            }
        } catch {
            Write-Log "Push failed: $_" "Red"
            Write-Log "Run 'git push origin master' manually" "Yellow"
        }
    }
    
    $remaining = $result.Groups.Count - $commitsThisRun
    if ($remaining -gt 0) {
        $daysRemaining = [Math]::Ceiling($remaining / $CommitsPerDay)
        Write-Log "`nRemaining: $remaining commit groups (~$daysRemaining more runs needed)" "Magenta"
        Write-Log "Run the script again to continue" "Cyan"
    } else {
        Write-Log "`nALL COMMITS COMPLETE!" "Green"
    }
}

# Main execution
try {
    Write-Log "`n=== AUTO COMMIT MANAGER v1.0 ===" "Cyan"
    
    if ($Status) {
        Show-Status
    } else {
        Start-CommitProcess -IsDryRun $DryRun
    }
    
} catch {
    Write-Log "FATAL ERROR: $_" "Red"
    exit 1
}
