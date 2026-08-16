param(
    [switch]$SkipBuild
)

$ErrorActionPreference = "Stop"

$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$HubRoot = Join-Path $RepoRoot "hub"
$SourceDist = Join-Path $HubRoot "dist"
$NativeDist = Join-Path $RepoRoot "native-hub\web\dist"

function Assert-InRepo {
    param([Parameter(Mandatory = $true)][string]$Path)

    $root = (Resolve-Path $RepoRoot).Path
    $resolved = if (Test-Path -LiteralPath $Path) {
        (Resolve-Path -LiteralPath $Path).Path
    } else {
        [System.IO.Path]::GetFullPath($Path)
    }

    if (-not $resolved.StartsWith($root, [System.StringComparison]::OrdinalIgnoreCase)) {
        throw "Refusing to operate outside repo: $resolved"
    }
}

Push-Location $HubRoot
try {
    if (-not $SkipBuild) {
        pnpm run build
        if ($LASTEXITCODE -ne 0) {
            throw "Hub build exited with code $LASTEXITCODE."
        }
    }
}
finally {
    Pop-Location
}

if (-not (Test-Path -LiteralPath (Join-Path $SourceDist "index.html"))) {
    throw "Hub dist is missing. Expected $SourceDist after build."
}

Assert-InRepo $NativeDist
if (Test-Path -LiteralPath $NativeDist) {
    Remove-Item -LiteralPath $NativeDist -Recurse -Force
}

New-Item -ItemType Directory -Force -Path $NativeDist | Out-Null
Copy-Item -Path (Join-Path $SourceDist "*") -Destination $NativeDist -Recurse -Force

Write-Host "Synced Hub assets to $NativeDist"
