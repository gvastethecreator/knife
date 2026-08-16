param(
    [string]$ZigVersion = "0.16.0",
    [switch]$Force
)

$ErrorActionPreference = "Stop"

$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$ToolsRoot = Join-Path $RepoRoot ".tools"
$ZigRoot = Join-Path $ToolsRoot "zig\$ZigVersion"
$ZigExe = Join-Path $ZigRoot "zig.exe"
$DownloadsRoot = Join-Path $ToolsRoot "downloads"

function Assert-InRepo {
    param([Parameter(Mandatory = $true)][string]$Path)
    $resolvedRoot = (Resolve-Path $RepoRoot).Path
    $resolved = if (Test-Path -LiteralPath $Path) {
        (Resolve-Path -LiteralPath $Path).Path
    } else {
        $Path
    }

    if (-not $resolved.StartsWith($resolvedRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
        throw "Refusing to operate outside repo: $resolved"
    }
}

Push-Location $RepoRoot
try {
    Write-Host "Installing the pinned Native SDK dependency with pnpm..."
    pnpm install --frozen-lockfile
    if ($LASTEXITCODE -ne 0) {
        throw "pnpm install exited with code $LASTEXITCODE."
    }

    $needsZig = $Force -or -not (Test-Path -LiteralPath $ZigExe)
    if (-not $needsZig) {
        $current = & $ZigExe version
        if ($current -ne $ZigVersion) {
            $needsZig = $true
        }
    }

    if ($needsZig) {
        Write-Host "Installing Zig $ZigVersion locally..."
        New-Item -ItemType Directory -Force -Path $DownloadsRoot | Out-Null

        $index = Invoke-RestMethod "https://ziglang.org/download/index.json"
        $zigEntry = $index.$ZigVersion.'x86_64-windows'
        if (-not $zigEntry) {
            throw "Zig $ZigVersion x86_64-windows was not found in the official download index."
        }

        $archivePath = Join-Path $DownloadsRoot "zig-x86_64-windows-$ZigVersion.zip"
        Invoke-WebRequest $zigEntry.tarball -OutFile $archivePath

        $actualHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $archivePath).Hash.ToLowerInvariant()
        if ($actualHash -ne $zigEntry.shasum) {
            throw "Zig archive hash mismatch. Expected $($zigEntry.shasum), got $actualHash."
        }

        $extractRoot = Join-Path $DownloadsRoot "zig-extract-$ZigVersion"
        Assert-InRepo $extractRoot
        if (Test-Path -LiteralPath $extractRoot) {
            Remove-Item -LiteralPath $extractRoot -Recurse -Force
        }
        New-Item -ItemType Directory -Force -Path $extractRoot | Out-Null
        Expand-Archive -LiteralPath $archivePath -DestinationPath $extractRoot -Force

        $expanded = Get-ChildItem -LiteralPath $extractRoot -Directory | Select-Object -First 1
        if (-not $expanded) {
            throw "Zig archive did not contain an expanded directory."
        }

        Assert-InRepo $ZigRoot
        if (Test-Path -LiteralPath $ZigRoot) {
            Remove-Item -LiteralPath $ZigRoot -Recurse -Force
        }
        New-Item -ItemType Directory -Force -Path (Split-Path $ZigRoot -Parent) | Out-Null
        Move-Item -LiteralPath $expanded.FullName -Destination $ZigRoot
        Remove-Item -LiteralPath $extractRoot -Recurse -Force
    }

    $zigVersionOutput = & $ZigExe version
    if ($zigVersionOutput -ne $ZigVersion) {
        throw "Expected Zig $ZigVersion, got $zigVersionOutput"
    }

    Write-Host "Native SDK setup complete."
    Write-Host "Zig: $ZigExe"
    Write-Host "Native CLI: $(Join-Path $RepoRoot 'node_modules\.bin\native.cmd')"
}
finally {
    Pop-Location
}
