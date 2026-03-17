# Organizadores de Archivos 📁

Scripts para renombrar, organizar y clasificar archivos y directorios.

## Scripts incluidos

### `organizer-RenameDirectories.py`

Capitaliza la primera letra de cada palabra en nombres de subdirectorios.

- **Ejemplo**: "mi carpeta ejemplo" → "Mi Carpeta Ejemplo"
- **Entrada**: Ruta de directorio
- **Salida**: Reporte de carpetas renombradas

### `organizer-RenameFiles.py`

Renombra archivos capitalizando palabras (excepto la primera).

- **Lógica**: Mantiene extensión, evita colisiones con sufijos numéricos
- **Entrada**: Ruta de carpeta
- **Salida**: `renamed_files.txt` con reporte

### `organizer-SearchSort.py`

Busca archivos por palabra clave y los mueve a subcarpetas.

- **Modo**: Interactivo, búsquedas múltiples hasta input vacío
- **Entrada**: Directorio + palabras clave
- **Salida**: Subcarpetas con nombres en Title Case

## Uso rápido

```bash
# No requiere dependencias adicionales (solo estándar de Python)

# Ejecutar cualquier script
python file-organizers/script_name.py
```

## Casos de uso típicos

- Organizar downloads por categorías
- Normalizar nombres de carpetas de proyectos
- Clasificar archivos multimedia por tags
