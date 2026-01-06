# PowerShell wrapper for running the protocol steps
param(
    [string]$Mode = "LOCAL",
    [switch]$Confirm
)

if ($Mode -eq "LOCAL") {
    Write-Host "EXECUTION MODE: LOCAL - run 'python main.py' as needed"
    exit 0
}

if (-not $Confirm -and $env:GPU_ALLOWED -ne "1") {
    Write-Error "GPU mode blocked: set GPU_ALLOWED=1 or pass -Confirm to proceed"
    exit 3
}

python .\run_protocol.py --mode GPU --confirm
