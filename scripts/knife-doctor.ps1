param(
    [switch]$Quick,
    [switch]$Frontend,
    [switch]$Full
)

$ErrorActionPreference = "Stop"

$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$Failures = New-Object System.Collections.Generic.List[string]
$OptionalFailures = New-Object System.Collections.Generic.List[string]

function Get-VcVars64Path {
    $candidates = @(
        "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat",
        "C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars64.bat"
    )

    foreach ($candidate in $candidates) {
        if (Test-Path -LiteralPath $candidate) {
            return $candidate
        }
    }

    return $null
}

function Invoke-WithNativeDevEnv {
    param(
        [Parameter(Mandatory = $true)][string]$Command
    )

    $vcVarsPath = Get-VcVars64Path
    if ($vcVarsPath) {
        Write-Host "Using native dev environment: $vcVarsPath"
        & $env:ComSpec /c "call `"$vcVarsPath`" && $Command"
        return
    }

    Write-Host "No vcvars64.bat found; running command in the current shell."
    & $env:ComSpec /c $Command
}

function Invoke-DoctorStep {
    param(
        [Parameter(Mandatory = $true)][string]$Name,
        [Parameter(Mandatory = $true)][scriptblock]$Script,
        [switch]$Optional
    )

    Write-Host ""
    Write-Host "== $Name =="
    try {
        $global:LASTEXITCODE = 0
        & $Script
        if ($global:LASTEXITCODE -ne 0) {
            throw "Command exited with code $global:LASTEXITCODE"
        }
        Write-Host "[OK] $Name"
    }
    catch {
        Write-Host "[FAIL] $Name"
        Write-Host $_.Exception.Message
        if ($Optional) {
            $OptionalFailures.Add($Name) | Out-Null
        }
        else {
            $Failures.Add($Name) | Out-Null
        }
    }
}

$runRustCore = -not $Frontend -and -not $Quick
$runFrontend = -not $Quick

Push-Location $RepoRoot
try {
    Invoke-DoctorStep "cargo metadata" { cargo metadata --format-version 1 --no-deps | Out-Null }
    Invoke-DoctorStep "plugin contract validation" { & (Join-Path $PSScriptRoot "validate-plugins.ps1") }
    Invoke-DoctorStep "Echo CLI smoke" { & (Join-Path $PSScriptRoot "smoke-echo.ps1") -RepoRoot $RepoRoot }

    if ($runRustCore) {
        Invoke-DoctorStep "cargo fmt --check" { cargo fmt --check }
        Invoke-DoctorStep "cargo clippy knife-cli" { cargo clippy -p knife-cli -- -D warnings }
        Invoke-DoctorStep "cargo test knife-cli" { cargo test -p knife-cli }
    }

    if ($runFrontend) {
        Invoke-DoctorStep "Hub frontend build" {
            Push-Location (Join-Path $RepoRoot "hub")
            try {
                pnpm run build
            }
            finally {
                Pop-Location
            }
        }
    }

    if ($Full) {
        Invoke-DoctorStep "cargo test workspace" { Invoke-WithNativeDevEnv "cargo test --workspace" } -Optional
    }
    else {
        Write-Host ""
        Write-Host "Skipping workspace/Tauri native build. Run scripts\knife-doctor.ps1 -Full after MSVC/UCRT headers are healthy."
    }
}
finally {
    Pop-Location
}

Write-Host ""
if ($Failures.Count -gt 0) {
    Write-Host "Knife doctor failed:"
    $Failures | ForEach-Object { Write-Host "- $_" }
    exit 1
}

Write-Host "Knife doctor required gates passed."
if ($OptionalFailures.Count -gt 0) {
    Write-Host "Optional gates failed:"
    $OptionalFailures | ForEach-Object { Write-Host "- $_" }
}
