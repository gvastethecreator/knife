# Agent rules

Knife is a Windows file-workflow repo: Tauri 2 Hub, knife-cli, isolated plugins. Mixed web, Rust, and native. Treat the Tauri desktop app as the production shell. Do not treat the Native SDK shell as production.

## Always

- Keep the current package manager.
- Do not change git history unless the user asked.
- Ask before removing product paths.
- Do not print or commit credentials. Report path plus type only.
- Tickets never go under tracked docs/. Live tickets live at .scratch/knife/issues/.
- logs/ is the only log sink.
- Preserve unrelated dirty work.
- User-facing Hub copy and plugin GUIs stay English.

## Commands

Use repo scripts.

- Hub preview: hub:dev
- Frontend check: hub:typecheck then hub:build
- Quick gate: doctor:quick
- Full gate: doctor
- Native shell: native:setup then native:doctor

Install with a frozen lockfile. If install hangs, retry with the copy import method and ignore-scripts. Do not wipe the shared store.

## Context

- Product and setup: readme.md
- Hub how to run: hub/README.md
- Plugin how to run: plugins/README.md
- Native shell limits: native-hub/README.md
- Dev checks: scripts/README.md

No project-local skills are required.

## Done

Changed files match current commands and paths. Credentials stay out of git. Checks that ran are recorded with pass or fail.
