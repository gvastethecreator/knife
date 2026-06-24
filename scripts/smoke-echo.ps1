param(
    [string]$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")),
    [string]$WorkDir = "",
    [switch]$KeepArtifacts
)

$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($WorkDir)) {
    $WorkDir = Join-Path $RepoRoot "tmp\knife-doctor"
}

New-Item -ItemType Directory -Force -Path $WorkDir | Out-Null

$inputPath = Join-Path $WorkDir "sample.txt"
$outputPath = Join-Path $WorkDir "sample_knife.json"
"knife doctor smoke" | Set-Content -LiteralPath $inputPath -Encoding UTF8

if (Test-Path -LiteralPath $outputPath) {
    Remove-Item -LiteralPath $outputPath -Force
}

$previousOverlay = $env:KNIFE_DISABLE_HUB_OVERLAY
$env:KNIFE_DISABLE_HUB_OVERLAY = "1"
try {
    cargo run -q -p knife-cli -- run com.knife.echo $inputPath --plugins-root (Join-Path $RepoRoot "plugins")
    if ($LASTEXITCODE -ne 0) {
        throw "knife-cli Echo smoke exited with code $LASTEXITCODE"
    }
}
finally {
    $env:KNIFE_DISABLE_HUB_OVERLAY = $previousOverlay
}

if (-not (Test-Path -LiteralPath $outputPath)) {
    throw "Echo smoke did not create $outputPath"
}

$result = Get-Content -Raw -LiteralPath $outputPath | ConvertFrom-Json
if ($result.plugin -ne "com.knife.echo") {
    throw "Unexpected plugin in smoke output: $($result.plugin)"
}
if ($result.extension -ne ".txt") {
    throw "Unexpected extension in smoke output: $($result.extension)"
}

Write-Host "Echo smoke output: $outputPath"

if (-not $KeepArtifacts) {
    Remove-Item -LiteralPath $WorkDir -Recurse -Force
}
