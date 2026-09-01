# Scripts

The scripts/ folder holds Knife development checks. End-user utilities live in plugins/.

## MVP doctor

The main gate is scripts/knife-doctor.ps1.

It validates Cargo metadata, plugin contracts, the Echo Metadata smoke, Rust format, CLI Clippy/test, and the Hub frontend build.

Modes:

- -Quick: contracts plus Echo canary. No Rust core or frontend.
- -Frontend: contracts, smoke, and Hub build.
- -Full: also tries the full workspace/Tauri path.

-Full loads vcvars64.bat when it finds Visual Studio BuildTools or Community, because the native crates need MSVC/UCRT INCLUDE, LIB, and PATH.

## Internal gates

Run these alone to isolate a failure:

- scripts/validate-plugins.ps1
- scripts/smoke-echo.ps1

## Plugins

User scripts live in plugins/. Each group has manifest.json, README.md, requirements.txt, config.json, a tool catalog, and a reusable GUI.

See plugins/README.md for the current layout.
