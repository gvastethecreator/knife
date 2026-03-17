# Herramientas VirtualDJ 🎧

Scripts específicos para gestión de archivos y datos de VirtualDJ.

## Scripts incluidos

### `vdj-backup.py`

Backup interactivo de carpetas VirtualDJ con fecha.

- **Carpetas**: `VirtualDJ` y `VDJ-BLADE`
- **Formato**: `CARPETA BACKUP YYYY-MM-DD`
- **Características**: Confirmación interactiva, barra de progreso
- **Dependencias**: `shutil`, `tqdm`, `termcolor`

### `vdj-stemextraction.py`

Extrae stems (canales de audio) de archivos .vdjstems a M4A.

- **Entrada**: Directorio con archivos .vdjstems
- **Salida**: M4A en subcarpeta `extracted/` (VOCAL, HITHAT, Bass, instruments, Kick)
- **Requiere**: `ffmpeg` en PATH
- **Dependencias**: `send2trash`, `termcolor`, `subprocess`

### `vdj-transfer.py`

Sincroniza archivos entre dos instalaciones de VirtualDJ.

- **Direcciones**: A→B o B→A (configurables)
- **Exclusiones**: `license.dat`, `.stignore`, `Desktop.ini`, `.stfolder`, `Cache\Covers`
- **Proceso**: Ejecuta backup previo, luego sincronización
- **Dependencias**: `shutil`, `tqdm`, `termcolor`

## Rutas típicas de VirtualDJ

- `D:\Documents\VirtualDJ` (configuración y biblioteca)
- `D:\VDJ-BLADE` (carpeta de música/samples)

## Uso rápido

```bash
# Instalar dependencias
pip install send2trash tqdm termcolor

# Asegurar ffmpeg en PATH para stemextraction
# Ejecutar scripts
python vdj-tools/script_name.py
```
