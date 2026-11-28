# record_terminal_demo.ps1 — PowerShell equivalent of record_terminal_demo.sh,
# for a Windows recording machine (the live run evidence in
# docs/HANDOFF_FOR_LOCAL_AGENT.md suggests a Windows + Chinese-locale setup).
#
# STATUS: written, mirrors the bash script's logic and narration-log format
# exactly. Not run end-to-end here (no Windows shell, no Flagsmith, no
# screen recorder in this sandbox).
#
# Start your own screen recorder (Win+Alt+R opens the Xbox Game Bar
# recorder with zero setup, or OBS if you have it) BEFORE running this
# script, then stop it when the script prints "DONE".
#
# Usage:
#   # Dry run:
#   .\record_terminal_demo.ps1
#
#   # Real run:
#   $env:FLAGSMITH_API_KEY = "<master api key>"
#   $env:FLAGSMITH_API_URL = "https://api.flagsmith.com/api/v1/"
#   $env:FLAGSMITH_ENVIRONMENT_KEY = "<environment key>"
#   $env:FLAGSMITH_BASE_URL = "http://localhost:3000"
#   .\record_terminal_demo.ps1

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoRoot = Split-Path -Parent $ScriptDir
$OutputDir = Join-Path $ScriptDir "output"
$LogFile = Join-Path $OutputDir "narration_log.tsv"
$PaceSeconds = if ($env:DEMO_PACE_SECONDS) { [int]$env:DEMO_PACE_SECONDS } else { 2 }

New-Item -ItemType Directory -Force -Path $OutputDir | Out-Null
Set-Content -Path $LogFile -Value "" -NoNewline

$DryRun = -not ($env:FLAGSMITH_API_KEY -and $env:FLAGSMITH_ENVIRONMENT_KEY)
$StartTime = Get-Date

function Write-Narration {
    param([string]$Text)
    Write-Host ">>> $Text"
    $elapsed = [int]((Get-Date) - $StartTime).TotalSeconds
    Add-Content -Path $LogFile -Value "$elapsed`t$Text"
    Start-Sleep -Seconds $PaceSeconds
}

function Invoke-OrDryRun {
    param([string]$Description, [scriptblock]$Action)
    if ($DryRun) {
        Write-Host "    [dry-run] would run: $Description"
    } else {
        & $Action
    }
}

Write-Host "=== Toggle Lab terminal demo ==="
if ($DryRun) {
    Write-Host "(DRY RUN -- set FLAGSMITH_API_KEY and FLAGSMITH_ENVIRONMENT_KEY for a real run)"
}
Write-Host "Start your screen recorder now if you haven't already."
Start-Sleep -Seconds $PaceSeconds

Write-Narration "Our signup form has six fields. Let's test a three-field version against it."

Write-Narration "First, create the multivariate flag with its two variants."
$envKey = if ($env:FLAGSMITH_ENVIRONMENT_KEY) { $env:FLAGSMITH_ENVIRONMENT_KEY } else { "<environment-key>" }
$experimentId = if ($env:DEMO_EXPERIMENT_ID) { $env:DEMO_EXPERIMENT_ID } else { "<experiment-id>" }
$baseUrl = if ($env:FLAGSMITH_BASE_URL) { $env:FLAGSMITH_BASE_URL } else { "http://localhost:3000" }

Invoke-OrDryRun "create flag" {
    bash (Join-Path $RepoRoot "skills/flagsmith-ship-and-prove/scripts/02_create_flag.sh") `
        signup_form_variant short_form long_form:long_form
}

Write-Narration "Now the metric and the experiment -- a 50/50 split, not started yet."
Invoke-OrDryRun "create metric and experiment" {
    bash (Join-Path $RepoRoot "skills/flagsmith-ship-and-prove/scripts/03_create_metric_and_experiment.sh") `
        $envKey signup_form_variant "Signup completed" signup_completed `
        "A 3-field signup form converts more visitors than our 6-field form." `
        short_form long_form:50
}

Write-Narration "Starting the experiment. This locks the flag and turns on live traffic allocation."
Invoke-OrDryRun "start experiment" {
    bash (Join-Path $RepoRoot "skills/flagsmith-ship-and-prove/scripts/04_start_experiment.sh") `
        $envKey $experimentId --yes
}

Write-Narration "Now some traffic -- a few hundred simulated visits, since four days isn't enough for real ones."
Invoke-OrDryRun "simulate traffic" {
    python (Join-Path $RepoRoot "traffic-simulator/simulate_traffic.py") `
        --base-url $baseUrl --num-users 400 --seed 7
}

Write-Narration "And the results -- which version is actually winning."
Invoke-OrDryRun "check results" {
    bash (Join-Path $RepoRoot "skills/flagsmith-ship-and-prove/scripts/05_check_results.sh") `
        $envKey $experimentId
}

Write-Narration "That's the whole loop: flag, experiment, result, all through the Flagsmith CLI, with a human approving every step that changes something live."

Write-Host ""
Write-Host "DONE. Narration log written to: $LogFile"
Write-Host "Stop your screen recorder now, then run stitch_video.py."
