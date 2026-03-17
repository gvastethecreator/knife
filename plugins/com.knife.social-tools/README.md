# Herramientas Sociales 🌐

Scripts para verificación y gestión de presencia en redes sociales.

## Scripts incluidos

### `users.py`

Checker de disponibilidad de handles/usernames en múltiples plataformas.

- **Plataformas**: X (Twitter), Instagram, GitHub, YouTube, TikTok
- **Entrada**: Handles desde archivo o generación automática
- **Salida**: Tabla en consola + CSV (`availability.csv`)
- **Características**:
  - Requests paralelos con aiohttp
  - Generación de patrones alternativos
  - Score de disponibilidad por handle
- **Dependencias**: `aiohttp`, `asyncio`, `csv`

## Reglas por plataforma

- **X**: ≤15 caracteres, letras/números (evita "_")
- **GitHub**: ≤39 caracteres, letras/números/-
- **YouTube**: 3-30 caracteres, letras/números
- **TikTok**: letras/números
- **Instagram**: ≤30 caracteres, letras/números

## Uso rápido

```bash
# Instalar dependencias
pip install aiohttp

# Verificar handles desde archivo
python social-tools/users.py --file handles.txt

# Generar patrones adicionales
python social-tools/users.py --gen

# Limitar cantidad para pruebas
python social-tools/users.py --subset 20
```

## Formato de entrada (archivo)

```
handle1
handle2
handle3
```

## Formato de salida CSV

```csv
handle,x,instagram,github,youtube,tiktok,score,checked_at
example,available,maybe_taken,available,available,maybe_taken,3,2025-09-21T...
```
