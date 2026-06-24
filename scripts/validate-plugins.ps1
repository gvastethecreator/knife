param(
    [string]$PluginsRoot = (Join-Path (Resolve-Path (Join-Path $PSScriptRoot "..")) "plugins")
)

$ErrorActionPreference = "Stop"
$allowedPlaceholders = @("file_path", "plugin_dir", "output_dir", "file_name", "file_stem")
$validatedPlugins = 0
$validatedTools = 0

Get-ChildItem -LiteralPath $PluginsRoot -Directory |
    Where-Object { -not $_.Name.StartsWith("_") } |
    ForEach-Object {
        $pluginDir = $_.FullName
        $manifestPath = Join-Path $pluginDir "manifest.json"
        if (-not (Test-Path -LiteralPath $manifestPath)) {
            throw "Missing manifest.json in $pluginDir"
        }

        $manifest = Get-Content -Raw -LiteralPath $manifestPath | ConvertFrom-Json
        if ([string]::IsNullOrWhiteSpace($manifest.id)) {
            throw "Manifest id is empty in $manifestPath"
        }
        if ($manifest.id -ne $_.Name) {
            throw "Manifest id '$($manifest.id)' does not match folder '$($_.Name)'"
        }
        if ([string]::IsNullOrWhiteSpace($manifest.name)) {
            throw "Manifest name is empty in $manifestPath"
        }
        if (-not $manifest.context_menu -or -not $manifest.context_menu.target -or $manifest.context_menu.target.Count -eq 0) {
            throw "Manifest targets are empty in $manifestPath"
        }
        if ([string]::IsNullOrWhiteSpace($manifest.context_menu.label)) {
            throw "Manifest context_menu.label is empty in $manifestPath"
        }
        if (-not $manifest.environment -or [string]::IsNullOrWhiteSpace($manifest.environment.type)) {
            throw "Manifest environment.type is empty in $manifestPath"
        }
        if ($manifest.environment.type -notin @("python", "system")) {
            throw "Unsupported environment.type '$($manifest.environment.type)' in $manifestPath"
        }
        if ([string]::IsNullOrWhiteSpace($manifest.run.command)) {
            throw "Manifest run.command is empty in $manifestPath"
        }

        $placeholders = [regex]::Matches($manifest.run.command, "\{\{([^}]+)\}\}") |
            ForEach-Object { $_.Groups[1].Value }
        foreach ($placeholder in $placeholders) {
            if ($allowedPlaceholders -notcontains $placeholder) {
                throw "Unsupported placeholder '$placeholder' in $manifestPath"
            }
        }

        $mainPath = Join-Path $pluginDir "main.py"
        if ($manifest.environment.type -eq "python" -and -not (Test-Path -LiteralPath $mainPath)) {
            throw "Python plugin is missing main.py: $pluginDir"
        }

        $catalogPath = Join-Path $pluginDir "tool_catalog.json"
        if (Test-Path -LiteralPath $catalogPath) {
            $catalog = Get-Content -Raw -LiteralPath $catalogPath | ConvertFrom-Json
            if (-not $catalog.tools) {
                throw "tool_catalog.json has no tools in $catalogPath"
            }

            foreach ($tool in $catalog.tools) {
                if ([string]::IsNullOrWhiteSpace($tool.key)) {
                    throw "Tool key is empty in $catalogPath"
                }
                if ([string]::IsNullOrWhiteSpace($tool.label)) {
                    throw "Tool '$($tool.key)' has no label in $catalogPath"
                }
                if ([string]::IsNullOrWhiteSpace($tool.script)) {
                    throw "Tool '$($tool.key)' has no script in $catalogPath"
                }
                $scriptPath = Join-Path $pluginDir $tool.script
                if (-not (Test-Path -LiteralPath $scriptPath)) {
                    throw "Tool '$($tool.key)' references missing script $scriptPath"
                }
                $validatedTools += 1
            }
        }

        $validatedPlugins += 1
    }

Write-Host "Validated $validatedPlugins plugins and $validatedTools catalog tools."
