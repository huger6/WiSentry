<#
.SYNOPSIS
Measures how well the models work in a room they were not trained on.

.DESCRIPTION
Uses the captures that already exist. Each room in -Rooms is left out once: the model is trained
on the other rooms and tested on that one (train --split room).

The runs:
  - cnn_gru (one model per seed and left-out room)
  - baseline, for comparison
  - optionally (-Distill) cnn_gru with distillation (much longer)

Each run starts only when the previous one has finished. A failed run is reported and the next
one still starts. The script ends by rebuilding the summary and printing each run's result and
duration. Each run's output is shown live and saved to models\runs\comparison_logs\<start time>_room_split\.

Do not start another training at the same time: they would share the GPU and stall.

.PARAMETER Rooms
Rooms to use, at least two (the `room` value in each capture's metadata). Default: sala_hugo,
academy_3, cozinha_mateus and sala_rodrigo.

.PARAMETER Seeds
Seeds of the network runs (default 0 1 2).

.PARAMETER Distill
Also run cnn_gru with distillation.

.PARAMETER DryRun
Print the commands without running them.

.PARAMETER Python
Python interpreter to use (default: the project's .venv).

.EXAMPLE
.\run_room_split.ps1
.\run_room_split.ps1 -DryRun
.\run_room_split.ps1 -Distill
.\run_room_split.ps1 -Rooms sala_hugo,academy_3,cozinha_mateus -Seeds 0,1
#>
param(
    [string[]]$Rooms = @("sala_hugo", "academy_3", "cozinha_mateus", "sala_rodrigo"),
    [int[]]$Seeds = @(0, 1, 2),
    [switch]$Distill,
    [switch]$DryRun,
    [string]$Python = (Join-Path $PSScriptRoot ".venv\Scripts\python.exe")
)

Set-Location $PSScriptRoot

if (@($Rooms | Select-Object -Unique).Count -lt 2) {
    Write-Host "At least two different rooms are needed: one to test on, the others to train on." -ForegroundColor Red
    exit 1
}
if (-not $DryRun -and -not (Test-Path $Python)) {
    Write-Host "Python not found: $Python (create the .venv or pass -Python)" -ForegroundColor Red
    exit 1
}

# --- The runs, in order ----------------------------------------------------------------
$train = @("-m", "ml_pipeline.training.train")
$split = @("--split", "room", "--rooms") + $Rooms
$network = @("--seeds") + @($Seeds | ForEach-Object { "$_" }) + @("--threshold", "0.8", "--time-stretch", "0.2")

$steps = @(
    @{ Name = "cnn_gru, left-out room";  Args = $train + @("--model", "cnn_gru") + $split + $network },
    @{ Name = "baseline, left-out room"; Args = $train + @("--model", "baseline") + $split + @("--threshold", "0.7") }
)
if ($Distill) {
    $steps += @{ Name = "cnn_gru, left-out room, distilled"; Args = $train + @("--model", "cnn_gru") + $split + $network + @("--distill") }
}
$steps += @{ Name = "summary"; Args = @("-m", "ml_pipeline.training.evaluate", "summary") }

# Live, readable output from Python through the pipe: unbuffered, and UTF-8 on both sides.
$env:PYTHONUNBUFFERED = "1"
$env:PYTHONUTF8 = "1"
try { [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false) } catch { }

$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$logDir = Join-Path $PSScriptRoot "models\runs\comparison_logs\${stamp}_room_split"
if (-not $DryRun) { New-Item -ItemType Directory -Force $logDir | Out-Null }

function Invoke-Step([string[]]$Arguments, [string]$LogPath) {
    # Runs one Python command, echoing every line and saving it to $LogPath.
    # Returns the exit code. Stderr lines (warnings, tracebacks) are kept as text.
    $writer = [System.IO.StreamWriter]::new($LogPath, $false, [System.Text.UTF8Encoding]::new($false))
    try {
        $writer.WriteLine("> $Python $($Arguments -join ' ')")
        & $Python @Arguments 2>&1 | ForEach-Object {
            $line = "$_"
            Write-Host $line
            $writer.WriteLine($line)
            $writer.Flush()
        }
        return $LASTEXITCODE
    }
    finally {
        $writer.Dispose()
    }
}

# --- Run everything ----------------------------------------------------------------------
$results = @()
$started = Get-Date

for ($i = 0; $i -lt $steps.Count; $i++) {
    $step = $steps[$i]
    $label = "[{0}/{1}] {2}" -f ($i + 1), $steps.Count, $step.Name
    Write-Host ""
    Write-Host "=== $label ===" -ForegroundColor Cyan
    Write-Host "python $($step.Args -join ' ')"

    if ($DryRun) { continue }

    $log = Join-Path $logDir ("{0:D2}_{1}.log" -f ($i + 1), ($step.Name -replace '[^A-Za-z0-9_]+', '_'))
    $t0 = Get-Date
    $code = Invoke-Step $step.Args $log
    $minutes = ((Get-Date) - $t0).TotalMinutes

    $results += [pscustomobject]@{ Step = $label; Exit = $code; Minutes = [math]::Round($minutes, 1) }
    if ($code -ne 0) {
        Write-Host "$label failed (exit $code); see $log" -ForegroundColor Red
    }
}

if ($DryRun) { exit 0 }

# --- Report --------------------------------------------------------------------------------
Write-Host ""
Write-Host "=== Done in $([math]::Round(((Get-Date) - $started).TotalMinutes, 1)) min; logs in $logDir ===" -ForegroundColor Cyan
$results | Format-Table -AutoSize | Out-String | Write-Host

$failed = @($results | Where-Object { $_.Exit -ne 0 })
if ($failed.Count) {
    Write-Host "$($failed.Count) step(s) failed." -ForegroundColor Red
    exit 1
}
Write-Host "Reports: docs\generated\training\ (files with _room_ in the name; summary.md has every run)." -ForegroundColor Green
exit 0
