# Knife 🔪

Knife es una herramienta de escritorio minimalista que funciona como una "navaja suiza" directamente en el menú contextual de tu sistema operativo (click derecho).

Inspirado en la simplicidad de utilidades de sistema y el poder de aislamiento de plataformas como Pinokio, Knife te permite ejecutar scripts pesados (modelos de IA locales, utilidades FFmpeg, automatizaciones) sin necesidad de abrir interfaces gráficas complejas ni lidiar con la terminal.

🎯 El Problema

Levantar una interfaz web entera (como ComfyUI o Automatic1111) o abrir un editor de video pesado solo para remover el fondo de una imagen o extraer el audio de un MP4 es lento e ineficiente.

💡 La Solución

Knife divide el problema en dos partes elegantes:

Knife Hub: Una interfaz limpia para descubrir, instalar y gestionar "Plugins" (flujos de trabajo).

Knife Core (CLI): Un ejecutable invisible y ultra-rápido escrito en Rust que se inyecta en el menú de Windows/OS. Ejecuta los plugins seleccionados en entornos totalmente aislados (sandboxed).

✨ Características Principales

Integración Nativa Cero-Fricción: Opciones dinámicas en el menú contextual del explorador de archivos.

Aislamiento Absoluto: Cada plugin vive en su propio entorno virtual (venv). Las dependencias masivas (como PyTorch) de un plugin jamás romperán las de otro.

Instalación en 1 Click: Un repositorio comunitario para instalar workflows complejos sin tocar la línea de comandos.

UX Transparente: Notificaciones nativas y retroalimentación visual no intrusiva mientras los procesos pesados corren de fondo.

📚 Documentación

Product Requirements Document (PRD)

Arquitectura del Sistema

Sistema de Plugins

Roadmap de Desarrollo

## Estado actual del MVP

- `knife-cli` en Rust ya ejecuta plugins desde `plugins/`
- existen plugins reales con GUI local reutilizable
- `hub/` contiene el primer scaffold funcional de **Knife Hub** con **Tauri + React + Tailwind**

## Cómo correr el Hub en desarrollo

Desde `d:\DEV\knife\hub`:

```bash
bun install
bun run build
bun run tauri dev
```

## Native SDK experimental

El repo tiene un shell paralelo en `native-hub/` para preparar la migración a
`vercel-labs/native` sin reemplazar todavía el Hub Tauri.

Desde `d:\DEV\knife`:

```powershell
.\scripts\setup-native-sdk.ps1
.\scripts\native-hub.ps1 Doctor
.\scripts\native-hub.ps1 Dev
```

La documentación de este ecosistema vive en `docs/native/README.md`.

### Qué hace ya el Hub

- lista plugins instalados
- instala plugins desde carpeta o `.zip`
- desinstala plugins
- registra y elimina entradas del menú contextual
- lanza la GUI de plugins que la tengan
- muestra un overlay flotante con progreso en tiempo real cuando `knife-cli` encuentra el binario `knife-hub`
- dispara notificaciones nativas al terminar una ejecución pesada

## Flujo actual de UX del Hito 4

- `knife-cli run` intenta abrir `knife-hub` en modo overlay si existe como binario hermano
- el Hub crea una ventana transparente tipo “pill” en la esquina inferior derecha
- el runner streamea `stdout/stderr` del plugin y convierte líneas `KNIFE_*` en progreso visual
- al terminar, el overlay muestra éxito/error, envía una notificación nativa y se cierra solo
