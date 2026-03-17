# Knife Hub

Primer scaffold del Hub de Knife con **Tauri + React + Tailwind**.

## Qué hace ya

- Lista plugins instalados leyendo `d:\DEV\knife\plugins`
- Instala plugins desde carpeta o `.zip`
- Desinstala plugins limpiando carpeta y registro de Windows
- Registra / desregistra el menú contextual desde la UI
- Lanza GUIs de plugins cuando existe `launch_gui.bat` o `gui.py`

## Estructura

- `src/` — frontend React
- `src-tauri/` — backend Rust + comandos IPC

## Comandos previstos

- `npm install`
- `npm run tauri dev`

## Nota

El Hub usa el `knife-cli` de desarrollo en `target/debug/knife-cli.exe` para el registro contextual. Eso alcanza perfecto para el MVP; luego se podrá empaquetar y resolver de forma más elegante en releases.
