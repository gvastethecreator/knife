# Knife Hub Native shell

Parallel Native SDK 0.9.0 shell that loads the existing React frontend with WebView2. This target checks a possible shell move. Tauri stays the main app because the Native bridge does not have functional parity yet.

## Setup

From the root: frozen lockfile install, then native:setup, native:doctor, and native:check.

native:setup keeps Native SDK in node_modules/ and Zig 0.16.0 in .tools/zig/0.16.0/.

## Local development and release

- native:dev opens the frontend on 127.0.0.1:3000.
- native:build writes a ReleaseFast executable to native-hub/zig-out/bin/.
- native:package cleans generated output first, rebuilds ReleaseFast, uses the Windows GUI subsystem, and writes native-hub/zig-out/package/knife-hub-0.1.0-windows-ReleaseFast/ without leftover assets.
- scripts/sync-native-hub-assets.ps1 builds hub/ and copies hub/dist/ to native-hub/web/dist/.

## Limit

The shell shows the frontend. It does not yet implement the full bridge to install, register, run, plugin GUIs, notifications, and overlay. Do not retire Tauri until that parity has runtime tests.
