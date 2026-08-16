# Knife Hub

Aplicación principal de Knife construida con Tauri 2, React 19, TypeScript 7, Vite 8 y Tailwind CSS 4.

## Responsabilidades

- Mostrar y filtrar el catálogo de plugins instalado.
- Activar o retirar acciones del menú contextual de Windows.
- Ejecutar una herramienta contra una ruta local.
- Instalar o desinstalar plugins.
- Mostrar actividad real de la sesión, diagnósticos y preferencias.
- Recibir progreso de `knife-cli` en la ventana overlay.

## Estructura

- `src/App.tsx`: composición del Hub y coordinación de estado.
- `src/domain/`: clasificación de catálogo y proyección de actividad.
- `src/components/`: controles compartidos pequeños.
- `src/views/`: vistas secundarias cargadas de forma diferida.
- `src/lib/api.ts`: adaptador Tauri y fallback explícito de navegador.
- `src-tauri/`: comandos Rust, ventana principal y overlay.

## Comandos

Ejecuta desde la raíz del repositorio:

```powershell
pnpm install --frozen-lockfile
pnpm run hub:dev
pnpm run hub:typecheck
pnpm run hub:build
pnpm --dir hub run tauri dev
pnpm --dir hub run tauri build
```

El servidor de desarrollo usa `127.0.0.1:3000`. El build de producción se emite en `hub/dist/`.

## Modos de ejecución

- **Tauri:** aplica registro, plugins, notificaciones y progreso reales.
- **Navegador:** permite QA del frontend. Las mutaciones son simuladas durante la sesión y el texto las marca como preview.
- **Overlay:** `?window=overlay` ofrece una previsualización de navegador; Tauri usa la ventana con label `overlay`.

El historial inicia vacío y sólo muestra resultados de ejecuciones ocurridas o reportadas por el plugin. Las operaciones de configuración siguen visibles en `Runs`, pero no se presentan como archivos procesados.
