<#
.SYNOPSIS
Trains a distilled cnn_gru with more teachers, then exports its receiver package at a high threshold.

.DESCRIPTION
In a distilled run, every fold trains one teacher per seed and then one student per seed. Each student
learns from the mean probability of all the teachers of its fold, and the final model is a student.
So -Teachers sets both the number of teachers and the number of students: 5 teachers take about
5/3 of the time of the usual 3.

The student imitates the average of its teachers. The more teachers there are, the more their
disagreements are averaged out, and the lower the student's probabilities get. At a fixed threshold
such as 0.8 that means fewer falls caught and fewer false alarms. If the recall at -Threshold is too
low, a lower -DistillWeight (for example 0.5) leans more on the labels and raises the probabilities.

The default threshold is 0.7. For the 3-teacher student of run 20261205_235053 (without room_hugo,
whose falls and non-falls come from different placements), 0.7 caught as many falls as the receiver's
model at 0.6 (73 % against 72 %) with half the false alarms (4.3 against 8.6 per hour), and 77 % of
its alarms were falls; 0.8 caught 63 % at 1.8 per hour. Check the students' operating points of the
new run before keeping it: with more teachers the same threshold catches fewer falls.

Defaults, from the runs of 2026-12-05:
  - augmentation: gain sigma 0.7, noise 0.2, time stretch 0.2 (better than 0.2 / 0.05 in every pairing)
  - patience 30: the OneCycle learning rate peaks at 30 % of the epochs (epoch 18 of 60), and with the
    default patience of 10 the final student of run 20261205_235053 stopped at epoch 22, before the
    low-rate phase, while the cross-validation students trained up to epoch 60

The steps run one after another:
  1. train --distill (cross-validation, then the final student on every capture)
  2. evaluate summary
  3. export build of that run at -Threshold, with --evaluate (integer vs float check). The package is
     written to models\runs\<run>\model.wsm; the firmware's built-in model is not touched.

Output is shown live and saved to models\runs\comparison_logs\<start time>_distilled\.
Do not start another training at the same time: they would share the GPU and stall.

.PARAMETER Rooms
Rooms to train on (the `room` value in each capture's metadata). Default: room_hugo, academy_3,
kitchen_mateus and room_rodrigo.

.PARAMETER Teachers
Seeds of the teachers (and of the students). Default 0 1 2 3 4: five teachers.

.PARAMETER Threshold
Alarm threshold used in the reports, by the final model and in the exported package. Default 0.7.

.PARAMETER DistillWeight
Share of the teachers' mean in the student's target; the rest is the label. Default 0.7.

.PARAMETER Patience
Epochs without a better validation score before a model stops. Default 30 (the training default is 10).

.PARAMETER GainSigma
Random overall gain of each training window (log-normal sigma). Default 0.7.

.PARAMETER NoiseFraction
Gaussian noise relative to each window's RMS. Default 0.2.

.PARAMETER NoExport
Skip the export step.

.PARAMETER DryRun
Print the commands without running them.

.PARAMETER Python
Python interpreter to use (default: the project's .venv).

.EXAMPLE
.\run_distilled.ps1
.\run_distilled.ps1 -DryRun
.\run_distilled.ps1 -Teachers 0,1,2,3,4,5,6 -Threshold 0.85
.\run_distilled.ps1 -DistillWeight 0.5
#>
param(
    [string[]]$Rooms = @("room_hugo", "academy_3", "kitchen_mateus", "room_rodrigo"),
    [int[]]$Teachers = @(0, 1, 2, 3, 4),
    [ValidateRange(0.01, 0.99)]
    [double]$Threshold = 0.7,
    [ValidateRange(0.01, 1.0)]
    [double]$DistillWeight = 0.7,
    [ValidateRange(1, 60)]
    [int]$Patience = 30,
    [double]$GainSigma = 0.7,
    [double]$NoiseFraction = 0.2,
    [switch]$NoExport,
    [switch]$DryRun,
    [string]$Python = (Join-Path $PSScriptRoot ".venv\Scripts\python.exe")
)

Set-Location $PSScriptRoot

if (-not $DryRun -and -not (Test-Path $Python)) {
    Write-Host "Python not found: $Python (create the .venv or pass -Python)" -ForegroundColor Red
    exit 1
}
if ($Teachers.Count -lt 2) {
    Write-Host "Distillation needs at least two teachers (-Teachers)." -ForegroundColor Red
    exit 1
}

$invariant = [System.Globalization.CultureInfo]::InvariantCulture
function Format-Number([double]$Value) { $Value.ToString($invariant) }

# --- The command -------------------------------------------------------------------------------
$train = @("-m", "ml_pipeline.training.train", "--model", "cnn_gru", "--distill", "--rooms") + $Rooms +
    @("--seeds") + @($Teachers | ForEach-Object { "$_" }) +
    @("--threshold", (Format-Number $Threshold),
      "--distill-weight", (Format-Number $DistillWeight),
      "--patience", "$Patience",
      "--time-stretch", "0.2",
      "--gain-sigma", (Format-Number $GainSigma),
      "--noise-fraction", (Format-Number $NoiseFraction))

# Live, readable output from Python through the pipe: unbuffered, and UTF-8 on both sides.
$env:PYTHONUNBUFFERED = "1"
$env:PYTHONUTF8 = "1"
try { [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false) } catch { }

$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$logDir = Join-Path $PSScriptRoot "models\runs\comparison_logs\${stamp}_distilled"

function Invoke-Step([string]$Name, [string[]]$Arguments, [string]$LogName) {
    # Runs one Python command, echoing every line and saving it to the log. Returns the exit code.
    Write-Host ""
    Write-Host "=== $Name ===" -ForegroundColor Cyan
    Write-Host "python $($Arguments -join ' ')"
    if ($DryRun) { return 0 }
    $writer = [System.IO.StreamWriter]::new((Join-Path $logDir $LogName), $false, [System.Text.UTF8Encoding]::new($false))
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

if (-not $DryRun) { New-Item -ItemType Directory -Force $logDir | Out-Null }
$started = Get-Date
$runsDir = Join-Path $PSScriptRoot "models\runs"
$before = @(Get-ChildItem $runsDir -Directory -ErrorAction SilentlyContinue | ForEach-Object Name)

# --- 1. Train ------------------------------------------------------------------------------------
$code = Invoke-Step "1/3 cnn_gru distilled, $($Teachers.Count) teachers" $train "01_train.log"
if ($code -ne 0) {
    Write-Host "Training failed (exit $code); see $logDir" -ForegroundColor Red
    exit 1
}

# --- 2. Summary ----------------------------------------------------------------------------------
$code = Invoke-Step "2/3 summary" @("-m", "ml_pipeline.training.evaluate", "summary") "02_summary.log"
if ($code -ne 0) { Write-Host "Summary failed (exit $code)" -ForegroundColor Red }

# --- 3. Export -----------------------------------------------------------------------------------
if (-not $NoExport) {
    $run = "<the new run>"
    if (-not $DryRun) {
        $new = @(Get-ChildItem $runsDir -Directory | Where-Object { $_.Name -like "*_cnn_gru_*" -and $before -notcontains $_.Name } |
            Sort-Object Name)
        if (-not $new.Count) {
            Write-Host "Could not find the new run in $runsDir; export it by hand." -ForegroundColor Red
            exit 1
        }
        $run = $new[-1].Name
    }
    $export = @("-m", "ml_pipeline.training.export", "build", $run, "--evaluate", "--threshold", (Format-Number $Threshold))
    $code = Invoke-Step "3/3 export at threshold $(Format-Number $Threshold)" $export "03_export.log"
    if ($code -ne 0) {
        Write-Host "Export failed (exit $code); see $logDir" -ForegroundColor Red
        exit 1
    }
}

if ($DryRun) { exit 0 }
Write-Host ""
Write-Host "=== Done in $([math]::Round(((Get-Date) - $started).TotalMinutes, 1)) min; logs in $logDir ===" -ForegroundColor Cyan
Write-Host "Report: docs\generated\training\ (see 'Distilled students' and their operating points)." -ForegroundColor Green
exit 0
