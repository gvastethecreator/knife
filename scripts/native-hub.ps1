param(
    [ValidateSet("Doctor", "Validate", "Check", "Dev", "Build", "Test", "Package")]
    [string]$Command = "Doctor",
    [switch]$Strict
)

$ErrorActionPreference = "Stop"

$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$NativeHubRoot = Join-Path $RepoRoot "native-hub"
$ZigBin = Join-Path $RepoRoot ".tools\zig\0.16.0"
$NativeBin = Join-Path $RepoRoot "node_modules\.bin"
$NativeCmd = Join-Path $NativeBin "native.cmd"
$PackageRoot = Join-Path $NativeHubRoot "zig-out\package"
$WindowsPackageOutput = Join-Path $PackageRoot "knife-hub-0.1.0-windows-ReleaseFast"

function Remove-GeneratedDirectory {
    param(
        [Parameter(Mandatory = $true)][string]$Path,
        [Parameter(Mandatory = $true)][string]$ExpectedParent
    )

    $resolvedPath = [System.IO.Path]::GetFullPath($Path)
    $resolvedParent = [System.IO.Path]::GetFullPath($ExpectedParent).TrimEnd('\', '/')
    $requiredPrefix = "$resolvedParent$([System.IO.Path]::DirectorySeparatorChar)"

    if (-not $resolvedPath.StartsWith($requiredPrefix, [System.StringComparison]::OrdinalIgnoreCase)) {
        throw "Refusing to remove generated output outside ${resolvedParent}: $resolvedPath"
    }

    if (Test-Path -LiteralPath $resolvedPath) {
        Remove-Item -LiteralPath $resolvedPath -Recurse -Force
    }
}

if (-not (Test-Path -LiteralPath (Join-Path $ZigBin "zig.exe"))) {
    throw "Zig 0.16.0 is missing. Run .\scripts\setup-native-sdk.ps1 first."
}

if (-not (Test-Path -LiteralPath $NativeCmd)) {
    throw "Native SDK CLI is missing. Run .\scripts\setup-native-sdk.ps1 first."
}

$env:PATH = "$ZigBin;$NativeBin;$env:PATH"

Push-Location $NativeHubRoot
try {
    switch ($Command) {
        "Doctor" {
            $args = @("doctor", "--manifest", "app.zon")
            if ($Strict) { $args += "--strict" }
            & $NativeCmd @args
        }
        "Validate" {
            & $NativeCmd "validate" "app.zon"
        }
        "Check" {
            $args = @("check", ".")
            if ($Strict) { $args += "--strict" }
            & $NativeCmd @args
        }
        "Dev" {
            & $NativeCmd "dev" "." "--yes"
        }
        "Build" {
            & $NativeCmd "build" "." "--yes"
        }
        "Test" {
            & $NativeCmd "test" "." "--yes"
        }
        "Package" {
            # Native SDK copies into the output directory. Start clean so old
            # hashed assets and WebView smoke profiles cannot enter a release.
            Remove-GeneratedDirectory -Path $WindowsPackageOutput -ExpectedParent $PackageRoot
            & (Join-Path $ZigBin "zig.exe") "build" "package" "-Doptimize=ReleaseFast" "-Dpackage-target=windows" "-Dnative-sdk-path=../node_modules/@native-sdk/cli"
        }
    }

    if ($LASTEXITCODE -ne 0) {
        throw "Native SDK command '$Command' exited with code $LASTEXITCODE."
    }
}
finally {
    Pop-Location
}
