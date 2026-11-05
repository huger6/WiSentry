[CmdletBinding(SupportsShouldProcess = $true, ConfirmImpact = 'Medium')]
param(
    [Parameter(Position = 0)]
    [ValidateRange(1, 2147483647)]
    [int] $Count = 1
)

$ErrorActionPreference = 'Stop'
$projectRoot = $PSScriptRoot
$rawRoot = Join-Path $projectRoot 'dataset\raw'
$processedRoot = Join-Path $projectRoot 'dataset\processed'
$figuresRoot = Join-Path $projectRoot 'docs\generated\figures'
$reportRoot = Join-Path $projectRoot 'docs\generated\processed'
$generationFile = Join-Path $projectRoot 'generation.txt'

# Capture generation numbers are encoded in collector-created CSV names.
$captures = @()
if (Test-Path -LiteralPath $rawRoot -PathType Container) {
    $captures = @(
        Get-ChildItem -LiteralPath $rawRoot -File -Recurse |
            ForEach-Object {
                $match = [regex]::Match($_.Name, '^test(?<generation>\d+)_.*\.csv$')
                if ($match.Success -and $_.Name -notmatch '\.events\.csv$') {
                    [pscustomobject]@{
                        Generation = [int]$match.Groups['generation'].Value
                        Stem = $_.BaseName
                        LabelDirectory = $_.DirectoryName
                    }
                }
            }
    )
}

$generations = @($captures.Generation | Sort-Object -Unique -Descending)
if ($generations.Count -eq 0) {
    Write-Host 'No capture generations were found to clean.'
    return
}

$selectedGenerations = @($generations | Select-Object -First $Count)
$selectedSet = @{}
foreach ($generation in $selectedGenerations) { $selectedSet[[string]$generation] = $true }
$selectedCaptures = @($captures | Where-Object { $selectedSet.ContainsKey([string]$_.Generation) })
$selectedStems = @($selectedCaptures.Stem | Sort-Object -Unique)

if ($selectedGenerations.Count -lt $Count) {
    Write-Warning "Only $($selectedGenerations.Count) generation(s) exist; all existing generations will be cleaned."
}

Write-Host "Selected generations (newest first): $($selectedGenerations -join ', ')"

# Remove each capture and its companion event/log files from the raw dataset.
foreach ($capture in $selectedCaptures) {
    $basePath = Join-Path $capture.LabelDirectory $capture.Stem
    foreach ($path in @("$basePath.csv", "$basePath.events.csv", (Join-Path $capture.LabelDirectory "logs\$($capture.Stem)"))) {
        if (Test-Path -LiteralPath $path) {
            if ($PSCmdlet.ShouldProcess($path, 'Delete capture and associated files')) {
                Remove-Item -LiteralPath $path -Recurse -Force
            }
        }
    }
}

# Remove processed counterparts and figures whose names match the captures.
foreach ($root in @($processedRoot, $figuresRoot)) {
    if (-not (Test-Path -LiteralPath $root -PathType Container)) { continue }
    Get-ChildItem -LiteralPath $root -File -Recurse |
        Where-Object { $selectedStems -contains $_.BaseName } |
        ForEach-Object {
            if ($PSCmdlet.ShouldProcess($_.FullName, 'Delete capture artifact')) {
                Remove-Item -LiteralPath $_.FullName -Force
            }
        }
}

# A preprocessing report is a snapshot; discard reports that mention a removed capture.
if ((Test-Path -LiteralPath $reportRoot -PathType Container) -and $selectedStems.Count -gt 0) {
    Get-ChildItem -LiteralPath $reportRoot -File -Recurse |
        Where-Object {
            $report = Get-Content -LiteralPath $_.FullName -Raw
            @($selectedStems | Where-Object { $report.IndexOf($_, [StringComparison]::OrdinalIgnoreCase) -ge 0 }).Count -gt 0
        } |
        ForEach-Object {
            if ($PSCmdlet.ShouldProcess($_.FullName, 'Delete report that references a removed capture')) {
                Remove-Item -LiteralPath $_.FullName -Force
            }
        }
}

# Rewind the counter to the newest generation that still has a raw capture.
$remainingGenerations = @(
    $captures |
        Where-Object { -not $selectedSet.ContainsKey([string]$_.Generation) } |
        ForEach-Object { $_.Generation } |
        Sort-Object -Unique -Descending
)
$newCounter = if ($remainingGenerations.Count -gt 0) { $remainingGenerations[0] } else { 0 }
if (Test-Path -LiteralPath $generationFile -PathType Leaf) {
    if ($PSCmdlet.ShouldProcess($generationFile, "Update counter to $newCounter")) {
        [System.IO.File]::WriteAllText($generationFile, "$newCounter`r`n")
    }
}

Write-Host "Done. Next generation counter: $($newCounter + 1)."
