$ErrorActionPreference = 'Stop'

$projectRoot = $PSScriptRoot

$generatedDirectories = @(
    (Join-Path $projectRoot 'dataset\raw'),
    (Join-Path $projectRoot 'dataset\processed'),
    (Join-Path $projectRoot 'docs\generated'),
    (Join-Path $projectRoot 'docs\heatmap\data'),
    (Join-Path $projectRoot 'docs\heatmap\imgs'),
    (Join-Path $projectRoot 'docs\heatmap\generated')
)

foreach ($directory in $generatedDirectories) {
    if (-not (Test-Path -LiteralPath $directory -PathType Container)) {
        continue
    }

    Get-ChildItem -LiteralPath $directory -Force | ForEach-Object {
        Remove-Item -LiteralPath $_.FullName -Recurse -Force
    }
}

$generationFiles = @(
    (Join-Path $projectRoot 'generation.txt'),
    (Join-Path $projectRoot 'docs\heatmap\generation.txt')
)

foreach ($generationFile in $generationFiles) {
    if (Test-Path -LiteralPath $generationFile -PathType Leaf) {
        [System.IO.File]::WriteAllText($generationFile, "0`r`n")
    }
}

Write-Host 'Documentos gerados eliminados e generation.txt reiniciado a 0.'