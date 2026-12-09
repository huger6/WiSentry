<#
.SYNOPSIS
Compares the default training augmentation with a wider random gain, and with a wider gain plus more noise.

.DESCRIPTION
Background (2026-12-05): fall strength depends on the exact board placement. In sala_hugo, moving the
emitter about 4 cm changed the falls from about 49x to about 4x their capture's median. The dataset
now mixes strong and weak falls, and the strong ones come from one placement only, so a model can learn
"strong window = fall". These runs test whether hiding the overall level helps:

  - default:          gain sigma 0.2, noise 0.05 (the current defaults)
  - wide gain:        gain sigma 0.7 (each window scaled by about 1/4x to 4x), noise 0.05
  - wide gain, noise: gain sigma 0.7, noise 0.2 (also lowers the contrast of strong windows)

Every run is cnn_gru on all the rooms in -Rooms, with the standard options of run_training_comparison.ps1
(seeds, threshold 0.8, time stretch 0.2, default mining and weight average). Each configuration runs
-Repeats times, one round of all three after another, so an interrupted run still leaves a complete round.
GPU training is not deterministic, and two identical runs can differ by about 6 pp, so compare the
repeats before reading a difference as real.

What to compare, per report and in summary.md:
  - fall recall and false alarms per hour (pooled, and by room: sala_hugo is the room this targets)
  - window AP and the seed spread

Each run starts only when the previous one has finished. A failed run is reported and the next one
still starts. The script ends by rebuilding the summary and printing each run's result and duration.
Each run's output is shown live and saved to models\runs\comparison_logs\<start time>_augmentation\.

Do not start another training at the same time: they would share the GPU and stall.

.PARAMETER Rooms
Rooms to train on (the `room` value in each capture's metadata). Default: sala_hugo, academy_3,
cozinha_mateus and sala_rodrigo.

.PARAMETER Seeds
Seeds of each run (default 0 1 2).

.PARAMETER Repeats
How many times each configuration runs (default 2).

.PARAMETER DryRun
Print the commands without running them.

.PARAMETER Python
Python interpreter to use (default: the project's .venv).

.EXAMPLE
.\run_augmentation_comparison.ps1
.\run_augmentation_comparison.ps1 -DryRun
.\run_augmentation_comparison.ps1 -Repeats 1
.\run_augmentation_comparison.ps1 -Rooms sala_hugo,academy_3 -Seeds 0,1
#>
param(
    [string[]]$Rooms = @("sala_hugo", "academy_3", "cozinha_mateus", "sala_rodrigo"),
    [int[]]$Seeds = @(0, 1, 2),
    [ValidateRange(1, 10)]
    [int]$Repeats = 2,
    [switch]$DryRun,
    [string]$Python = (Join-Path $PSScriptRoot ".venv\Scripts\python.exe")
)

Set-Location $PSScriptRoot

if (-not $DryRun -and -not (Test-Path $Python)) {
    Write-Host "Python not found: $Python (create the .venv or pass -Python)" -ForegroundColor Red
    exit 1
}

# --- The runs, in order ----------------------------------------------------------------
$train = @("-m", "ml_pipeline.training.train", "--model", "cnn_gru", "--rooms") + $Rooms
$network = @("--seeds") + @($Seeds | ForEach-Object { "$_" }) + @("--threshold", "0.8", "--time-stretch", "0.2")

$configs = @(
    @{ Name = "default (gain 0.2, noise 0.05)";      Args = @("--gain-sigma", "0.2", "--noise-fraction", "0.05") },
    @{ Name = "wide gain (gain 0.7, noise 0.05)";    Args = @("--gain-sigma", "0.7", "--noise-fraction", "0.05") },
    @{ Name = "wide gain, noise (gain 0.7, noise 0.2)"; Args = @("--gain-sigma", "0.7", "--noise-fraction", "0.2") }
)

$steps = @()
for ($r = 1; $r -le $Repeats; $r++) {
    foreach ($config in $configs) {
        $steps += @{ Name = "cnn_gru, $($config.Name), round $r"; Args = $train + $network + $config.Args }
    }
}
$steps += @{ Name = "summary"; Args = @("-m", "ml_pipeline.training.evaluate", "summary") }

# Live, readable output from Python through the pipe: unbuffered, and UTF-8 on both sides.
$env:PYTHONUNBUFFERED = "1"
$env:PYTHONUTF8 = "1"
try { [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false) } catch { }

$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$logDir = Join-Path $PSScriptRoot "models\runs\comparison_logs\${stamp}_augmentation"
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
Write-Host "Reports: docs\generated\training\ (summary.md has every run; the Gain / noise column tells them apart)." -ForegroundColor Green
exit 0
