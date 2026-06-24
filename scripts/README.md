# Scripts

La carpeta `scripts/` aloja chequeos de desarrollo del proyecto Knife.
Las utilidades de usuario final viven en `plugins/`.

## Doctor del MVP

Ejecuta la puerta principal del MVP PowerToys-style:

```powershell
.\scripts\knife-doctor.ps1
```

Valida metadata Cargo, contratos de plugins, smoke `Echo Metadata`, formato Rust,
clippy/test del CLI y build frontend del Hub.

Modos disponibles:

- `.\scripts\knife-doctor.ps1 -Quick`: contratos + smoke canary, sin Rust core ni frontend.
- `.\scripts\knife-doctor.ps1 -Frontend`: contratos + smoke + build del Hub.
- `.\scripts\knife-doctor.ps1 -Full`: tambien intenta workspace/Tauri completo.

`-Full` carga automaticamente `vcvars64.bat` cuando encuentra Visual Studio
BuildTools/Community, porque los crates nativos necesitan `INCLUDE`, `LIB` y
`PATH` de MSVC/UCRT.

## Gates internos

Estos scripts se pueden ejecutar por separado cuando se quiere aislar un fallo:

- `.\scripts\validate-plugins.ps1`
- `.\scripts\smoke-echo.ps1`

## Plugins

Los scripts de usuario fueron migrados a `plugins/` y ahora cada grupo vive dentro
de su plugin correspondiente, con:

- `manifest.json`
- `README.md`
- `requirements.txt`
- `config.json`
- catalogo de herramientas
- interfaz GUI reutilizable

Consulta `plugins/README.md` para ver la nueva organizacion.
