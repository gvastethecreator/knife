<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://shieldcn.dev/header/document.svg?title=Knife&subtitle=File+workflows%2C+one+right-click+away&logo=windows&theme=cyan&align=center&mode=dark" />
    <img alt="Knife — file workflows, one right-click away" src="https://shieldcn.dev/header/document.svg?title=Knife&subtitle=File+workflows%2C+one+right-click+away&logo=windows&theme=cyan&align=center&mode=light" />
  </picture>
</p>

<p align="center">
  <a href="https://github.com/gvastethecreator/knife/actions/workflows/ci.yml"><img alt="CI status" src="https://shieldcn.dev/github/ci/gvastethecreator/knife.svg?workflow=ci&branch=main&variant=secondary&size=xs" /></a>
  <a href="https://gvastethecreator.github.io/knife/"><img alt="Project site" src="https://shieldcn.dev/badge/site-pages-087f86.svg?logo=githubpages&variant=branded&size=xs" /></a>
  <a href="https://nodejs.org/"><img alt="Node.js 22.12 or newer" src="https://shieldcn.dev/badge/Node.js-22.12%2B-339933.svg?logo=nodedotjs&variant=branded&size=xs" /></a>
  <a href="https://pnpm.io/"><img alt="pnpm 11.20" src="https://shieldcn.dev/badge/pnpm-11.20-f69220.svg?logo=pnpm&variant=branded&size=xs" /></a>
  <a href="https://github.com/gvastethecreator/knife/stargazers"><img alt="GitHub stars" src="https://shieldcn.dev/github/stars/gvastethecreator/knife.svg?variant=secondary&size=xs" /></a>
</p>

Knife runs local file workflows from Windows Explorer without opening a heavyweight application. Knife Hub discovers, configures, tests, and diagnoses tools; `knife-cli` validates and runs each plugin in its isolated environment.

[Project site](https://gvastethecreator.github.io/knife/) · [Source and issues](https://github.com/gvastethecreator/knife) · [Code map](docs/codemap/codemap.html)

## Product tour

These captures use Knife Hub's browser preview. Native-only actions are clearly identified and no personal files are shown.

| Tool catalog | Run history |
| --- | --- |
| <img src="docs/assets/screenshots/tools-catalog.webp" alt="Knife Hub tool catalog showing the RMBG workflow and Explorer integration controls" /> | <img src="docs/assets/screenshots/run-history.webp" alt="Knife Hub run history with the local canary input" /> |
| **Diagnostics** | **Settings** |
| <img src="docs/assets/screenshots/diagnostics.webp" alt="Knife Hub diagnostics showing installed tools, runtime paths, and suggested checks" /> | <img src="docs/assets/screenshots/settings.webp" alt="Knife Hub settings for local plugin installation and manual-run confirmation" /> |

## Current status

- Windows 10/11 is the primary operating platform.
- `hub/` is the main desktop app: Tauri 2, React 19, and Tailwind CSS 4.
- `crates/knife-cli/` contains the Rust runner used by the Hub and Explorer context menu.
- `plugins/` contains 13 plugins and 21 catalog tools covered by contract validation.
- `native-hub/` is an experimental Native SDK 0.9.0 shell. It does not replace the Tauri backend yet.
- pnpm 11 owns the workspace. Knife does not depend on Bun APIs or a Bun runtime.
- The user-facing Hub, plugin GUIs, catalog copy, prompts, progress messages, and errors are English-only.

## Requirements

- Node.js 22.12 or newer.
- pnpm 11.20.0 or newer, preferably through Corepack.
- Stable Rust with the Windows MSVC target.
- Visual Studio 2022 Build Tools or Community with C++ and the Windows SDK.
- Python for plugins that create a dedicated virtual environment.
- WebView2 Runtime for the desktop apps.

## Quick start

From the repository root:

```powershell
corepack enable
pnpm install --frozen-lockfile
pnpm run hub:dev
```

Do not use `npm install` or generate another lockfile. `pnpm-lock.yaml` is the reproducible source for both JavaScript packages in the workspace.

Python requirements are also pinned. Each plugin owns its `.venv`; Knife reruns `setup_command` when the command or `requirements.txt` content changes, so a legacy marker cannot keep a stale environment active.

## Development and build

```powershell
# Browser preview
pnpm run hub:dev

# Frontend checks
pnpm run hub:typecheck
pnpm run hub:build

# Tauri desktop app
pnpm --dir hub run tauri dev
pnpm --dir hub run tauri build
```

Browser mode previews actions that require Tauri. Windows registration, real plugin execution, native notifications, and the progress overlay require the Tauri app.

## VS Code tasks

`.vscode/tasks.json` provides shortcuts for install, development, build, Tauri, packaging, checks, verification, tests, linting, plugin runs, plugin GUIs, and Native SDK operations.

## Quality gates

```powershell
pnpm run doctor:quick
pnpm run doctor:frontend
pnpm run doctor
```

`pnpm run doctor` loads `vcvars64.bat` when available and validates plugin contracts, the Echo Metadata canary, Rust formatting and Clippy, CLI tests, the Hub build, and workspace tests.

Dependency gates:

```powershell
pnpm outdated --recursive --format json
pnpm audit --audit-level high
cargo update --dry-run --verbose
```

## Experimental Native SDK shell

```powershell
pnpm run native:setup
pnpm run native:doctor
pnpm run native:check
pnpm run native:build
pnpm run native:package
```

The Windows production package is written to `native-hub/zig-out/package/knife-hub-0.1.0-windows-ReleaseFast/` and uses the GUI subsystem. See [the Native SDK notes](docs/native/README.md) for bridge scope and limitations.

## Documentation

- [System architecture](arquitectura.md)
- [Plugin contracts](plugins.md)
- [Plugin organization](plugins/README.md)
- [Dependency and update policy](docs/DEPENDENCIES.md)
- [Maintenance review](docs/maintenance/maintenance-review-2026-08-08.md)
- [Architecture review](docs/architecture/architecture-review-2026-08-08.md)
- [Performance review](docs/performance/performance-review-2026-08-08.md)
- [User-experience review](docs/ux/user-experience-review-2026-08-08.md)
- [Quality review](docs/quality/quality-review-2026-08-08.md)

## Support development

<p align="center">
  <a href="https://github.com/sponsors/gvastethecreator/"><img src="https://shieldcn.dev/badge/%E2%9D%A4-sponsor%20this%20project-red.svg?animate=pulse" alt="Sponsor this project" /></a>
  <a href="https://ko-fi.com/gvaste"><img src="https://shieldcn.dev/badge/Ko--fi-support%20development-ff5e5b.svg?logo=kofi&variant=branded" alt="Support development on Ko-fi" /></a>
</p>
