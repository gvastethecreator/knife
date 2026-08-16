# Knife Hub Native Shell

Shell paralelo de Native SDK 0.8.1 para cargar el frontend React existente con WebView2. Este target valida una posible migración de shell; Tauri sigue siendo la aplicación principal porque el puente Native todavía no ofrece paridad funcional.

## Preparación

Desde la raíz:

```powershell
pnpm install --frozen-lockfile
pnpm run native:setup
pnpm run native:doctor
pnpm run native:check
```

`native:setup` conserva Native SDK en `node_modules/` y Zig 0.16.0 en `.tools/zig/0.16.0/`.

## Desarrollo y release local

```powershell
pnpm run native:dev
pnpm run native:build
pnpm run native:package
```

- `native:dev` abre el frontend servido por pnpm en `127.0.0.1:3000`.
- `native:build` genera un ejecutable `ReleaseFast` en `native-hub/zig-out/bin/`.
- `native:package` limpia primero su salida generada, recompila en `ReleaseFast`, usa el subsistema GUI de Windows y genera `native-hub/zig-out/package/knife-hub-0.1.0-windows-ReleaseFast/` sin assets de builds anteriores.
- `scripts/sync-native-hub-assets.ps1` construye `hub/` y copia `hub/dist/` a `native-hub/web/dist/`.

## Diseño

- `app.zon` declara la ventana, el origen local y el motor WebView2.
- `build.zig` enlaza WebView2, Direct2D, DirectWrite y el renderer GPU exigido por Native SDK 0.8.1.
- `WebView2Loader.dll` se instala junto al ejecutable y se incluye en el paquete.
- `../hub/` continúa siendo la única fuente del frontend.

## Límite operativo

El shell muestra el frontend, pero aún no implementa el puente completo hacia instalación, registro, ejecución, GUI de plugins, notificaciones y overlay. No se debe retirar Tauri hasta cerrar esa paridad con pruebas de runtime.
