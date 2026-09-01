# Knife Hub

Main Knife app. Tauri 2, React 19, TypeScript, Vite, and Tailwind CSS 4.

## What it does

- Show and filter the installed plugin catalog.
- Add or remove Windows context-menu actions.
- Run a tool against a local path.
- Install or uninstall plugins.
- Show session activity, diagnostics, and preferences.
- Receive knife-cli progress in the overlay window.

## Commands

Run from the repository root:

- hub:dev
- hub:typecheck
- hub:build
- Tauri dev and build from the hub package

The dev server uses 127.0.0.1:3000. Production output is hub/dist/.

## Run modes

- Tauri: real register, plugins, notifications, and progress.
- Browser: frontend QA. Mutations are simulated for the session and marked as preview.
- Overlay: query window=overlay is a browser preview. Tauri uses the window labeled overlay.

History starts empty and only shows runs that happened or that a plugin reported. Settings operations stay visible in Runs, but they are not shown as processed files.
