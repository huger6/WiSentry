<#
.SYNOPSIS
Runs the standard training comparison one run after another, then rebuilds the summary.

.DESCRIPTION
Each run starts only when the previous one has finished. A failed run is reported and the
next one still starts. The script ends after the last run and `evaluate summary`, and prints
a table with each run's result and duration.

The runs, over the rooms in -Rooms:
  - cnn_gru on all rooms together, with and without hard-negative mining, and with distillation
    (one student per seed and fold, trained on the mean of the fold's seed models; about twice as long)
  - baseline on all rooms together
  - cnn_gru per room, with and without mining
  - baseline per room
  - optionally (-RoomSplit) cnn_gru across rooms (--split room: tested on rooms it was not trained on)

Each run's output is shown live and saved to models\runs\comparison_logs\<start time>\.

.PARAMETER Rooms
Rooms to train on (the `room` value in each capture's metadata). Default: sala_hugo, academy_3,
cozinha_mateus and sala_rodrigo. Each room adds three per-room runs.

.PARAMETER RoomSplit
Also run the cross-room cnn_gru (--split room).

.PARAMETER DryRun
Print the commands without running them.

.PARAMETER Seeds
Seeds of the network runs (default 0 1 2). More seeds only make the comparison more reliable;
the receiver still runs one network.

.PARAMETER Python
Python interpreter to use (default: the project's .venv).

.EXAMPLE
.\run_training_comparison.ps1
.\run_training_comparison.ps1 -RoomSplit
.\run_training_comparison.ps1 -DryRun
.\run_training_comparison.ps1 -Seeds 0,1,2,3,4
.\run_training_comparison.ps1 -Rooms sala_hugo,academy_3,cozinha_mateus
#>
param(
    [string[]]$Rooms = @("sala_hugo", "academy_3", "cozinha_mateus", "sala_rodrigo"),
    [switch]$RoomSplit,
    [switch]$DryRun,
    [int[]]$Seeds = @(0, 1, 2),
    [string]$Python = (Join-Path $PSScriptRoot ".venv\Scripts\python.exe")
)

Set-Location $PSScriptRoot

# --- Shared options --------------------------------------------------------------------
$network = @("--seeds") + @($Seeds | ForEach-Object { "$_" }) + @("--threshold", "0.8", "--time-stretch", "0.2")
$baseline = @("--threshold", "0.7")
$noMining = @("--mining-every", "0")
$distill = @("--distill")
$allRooms = @("--rooms") + $Rooms

# --- The runs, in order ----------------------------------------------------------------
$steps = @(
    @{ Name = "cnn_gru, all rooms, mining";        Args = @("--model", "cnn_gru") + $allRooms + $network },
    @{ Name = "cnn_gru, all rooms, no mining";     Args = @("--model", "cnn_gru") + $allRooms + $network + $noMining },
    @{ Name = "cnn_gru, all rooms, distilled";     Args = @("--model", "cnn_gru") + $allRooms + $network + $distill },
    @{ Name = "baseline, all rooms";               Args = @("--model", "baseline") + $allRooms + $baseline }
)
foreach ($room in $Rooms) {
    $steps += @{ Name = "cnn_gru, $room, mining";    Args = @("--model", "cnn_gru", "--rooms", $room) + $network }
    $steps += @{ Name = "cnn_gru, $room, no mining"; Args = @("--model", "cnn_gru", "--rooms", $room) + $network + $noMining }
}
foreach ($room in $Rooms) {
    $steps += @{ Name = "baseline, $room"; Args = @("--model", "baseline", "--rooms", $room) + $baseline }
}
if ($RoomSplit) {
    $steps += @{ Name = "cnn_gru, cross-room"; Args = @("--model", "cnn_gru", "--split", "room") + $allRooms + $network }
}

if (-not $DryRun -and -not (Test-Path $Python)) {
    Write-Host "Python not found: $Python (create the .venv or pass -Python)" -ForegroundColor Red
    exit 1
}

# Live, readable output from Python through the pipe: unbuffered, and UTF-8 on both sides.
$env:PYTHONUNBUFFERED = "1"
$env:PYTHONUTF8 = "1"
try { [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false) } catch { }

$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$logDir = Join-Path $PSScriptRoot "models\runs\comparison_logs\$stamp"
if (-not $DryRun) { New-Item -ItemType Directory -Force $logDir | Out-Null }

function Invoke-Step([string]$Name, [string[]]$Arguments, [string]$LogPath) {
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
$all = @($steps | ForEach-Object { @{ Name = $_.Name; Args = @("-m", "ml_pipeline.training.train") + $_.Args } })
$all += @{ Name = "summary"; Args = @("-m", "ml_pipeline.training.evaluate", "summary") }

$results = @()
$started = Get-Date

for ($i = 0; $i -lt $all.Count; $i++) {
    $step = $all[$i]
    $label = "[{0}/{1}] {2}" -f ($i + 1), $all.Count, $step.Name
    Write-Host ""
    Write-Host "=== $label ===" -ForegroundColor Cyan
    Write-Host "python $($step.Args -join ' ')"

    if ($DryRun) { continue }

    $log = Join-Path $logDir ("{0:D2}_{1}.log" -f ($i + 1), ($step.Name -replace '[^A-Za-z0-9_]+', '_'))
    $t0 = Get-Date
    $code = Invoke-Step $step.Name $step.Args $log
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
Write-Host "Reports: docs\generated\training\ (summary.md has every run)." -ForegroundColor Green
exit 0
