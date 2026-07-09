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
            & (Join-Path $ZigBin "zig.exe") "build" "package" "-Dpackage-target=windows" "-Dnative-sdk-path=../node_modules/@native-sdk/cli"
        }
    }
}
finally {
    Pop-Location
}
