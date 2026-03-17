"""Checker de disponibilidad de handles en X/IG/GitHub/YouTube/TikTok.

Salida:
- Consola (tabla)
- CSV: availability.csv

Requisitos: Python 3.10+, aiohttp
    pip install aiohttp

Notas de reglas (resumen):
- X: <=15, letras/números/_ (evita "_")
- GitHub: <=39, letras/números/-
- YouTube: 3–30, letras/números
- TikTok: letras/números
- Instagram: <=30, letras/números
"""
from __future__ import annotations
import asyncio, aiohttp, csv, random, re
from datetime import datetime

# ====== Semillas: los 200 candidatos de arriba ======
SEEDS = [
  # A
  "lllllllclllllll","lllllllxlllllll","lllllllvlllllll","lllllllzlllllll","lllllllqlllllll","lllllllklllllll",
  "llllllljlllllll","lllllllylllllll","lllllllwlllllll","lllllllnlllllll","lllllllmlllllll","lllllllrlllllll",
  "llllllltlllllll","lllllllplllllll","lllllllslllllll","llllllldlllllll","lllllllglllllll","lllllllhlllllll",
  "lllllllblllllll","lllllllflllllll","lllllllilllllll","lllllllulllllll","lllllllolllllll","lllllllalllllll",
  "lllllllelllllll","lllllll1lllllll","lllllll7lllllll","lllllll0lllllll","lllllll9lllllll","lllllll5lllllll",
  # B
  "lclclclclclclcl","lxlxlxlxlxlxlxl","lvlvlvlvlvlvlvl","lzlzlzlzlzlzlzl","lqlqlqlqlqlqlql","lklklklklklklkl",
  "ljljljljljljljl","lylylylylylylyl","lwlwlwlwlwlwlwl","lnlnlnlnlnlnlnl","xvxvxvxvxvxvxvx","xzxzxzxzxzxzxzx",
  "xqxqxqxqxqxqxqx","xkxkxkxkxkxkxkx","xjxjxjxjxjxjxjx","xyxyxyxyxyxyxyx","xwxwxwxwxwxwxwx","xnxnxnxnxnxnxnx",
  "vxvxvxvxvxvxvxv","vzvzvzvzvzvzvzv","vqvqvqvqvqvqvqv","vkvkvkvkvkvkvkv","vjvjvjvjvjvjvjv","vyvyvyvyvyvyvyv",
  "vwvwvwvwvwvwvwv","vnvnvnvnvnvnvnv","zxzxzxzxzxzxzxz","zqzqzqzqzqzqzqz","zkzkzkzkzkzkzkz","zjzjzjzjzjzjzjz",
  # C
  "zx9xz","kv7vk","q1x1q","v0x0v","z7v7z","x8l8x","v5k5v","q2v2q","k3x3k","z4y4z","x7v7x","v9z9v","q0x0q","k6v6k",
  "z8x8z","x9k9x","v3x3v","q7v7q","k9x9k","z1v1z","x0z0x","v2k2v","q8x8q","k1v1k","z6x6z","x4v4x","v7x7v","q3k3q",
  "k8z8k","z9x9z",
  # D
  "0a1f3c","1b3e7a","2c5d9e","3d7a0f","4e9b1c","5f0a2d","6a2c4e","7b4d6f","8c6e0a","9d8f1b","0e1a3c","1f3b5d","2a5c7e",
  "3b7e9a","4c9a0d","5d0c2e","6e2a4f","7f4b6a","8a6c0e","9b8e1f","0c1e3a","1d3f5b","2e5a7c","3f7b9e","4a9c0b","5b0d2a",
  "6c2f4b","7d4a6c","8e6b0d","9f8a1e",
  # E
  "zxv7xvz","kvx9xvk","qzx1xzq","vxl0lxv","zkv3vkz","xvz5zvx","qvk7kvq","vzx8xzv","xkv2vkx","zvx4xvz","kvz6zvk","qvx8xvq",
  "vxk1kxv","zxk2kxz","xqv3vqx","vkz4zkv","xvz6zvx","qzk7kzq","vxq8qxv","zkx9xkz","xvk0kvx","qvz1zvq","vzx3xzv","xqk4kqx",
  "zkv5vkz","vxz7zxv","kxz8zxk","qvx9xvq","xzk0kzx","vqx2xqv",
  # F
  "lclclclclclclc1","lxlxlxlxlxlxlx2","lvlvlvlvlvlvlv3","lzlzlzlzlzlzlz4","xvxvxvxvxvxvxv5","xzxzxzxzxzxzxz6",
  "vkvkvkvkvkvkvk7","vzvzvzvzvzvzvz8","zqzqzqzqzqzqz9","xyxyxyxyxyxyx0",
  # G
  "z9z9z","x7x7x","v0v0v","q1q1q","k2k2k","j3j3j","y4y4y","w5w5w","n6n6n","m8m8m",
  # H
  "xx0xx1x","vv7vv8v","zz9zz0z","qq1qq2q","kk3kk4k","jj5jj6j","yy7yy8y","ww9ww0w","nn1nn2n","mm3mm4m","rr5rr6r",
  "tt7tt8t","pp9pp0p","ss1ss2s","dd3dd4d","gg5gg6g","hh7hh8h","bb9bb0b","ff1ff2f","xx3xx4x","vv5vv6v","zz7zz8z",
  "qq9qq0q","kk1kk2k","jj3jj4j","yy5yy6y","ww7ww8w","nn9nn0n","mm1mm2m","rr3rr4r",
]

# ====== Generadores de patrones (por si quieres ampliar) ======
def odd_one_out(base: str, sentinel: str, length: int = 15) -> str:
    assert length % 2 == 1
    mid = length // 2
    return base * mid + sentinel + base * mid

def alternating(a: str, b: str, length: int = 15) -> str:
    s = "".join((a if i % 2 == 0 else b) for i in range(length))
    return s

def pal_digit(a: str, d: str) -> str:
    # palíndromo de 5: a d a d a (e.g., z9z9z)
    return a + d + a + d + a

def noise_triplet(a: str, b: str, d: str) -> str:
    # 7 chars: a b d b a d b (espejos con dígito)
    return a + b + d + b + a + d + b

# ====== Verificador de disponibilidad ======
PLATFORMS = {
    "x":        lambda u: f"https://x.com/{u}",
    "instagram":lambda u: f"https://www.instagram.com/{u}/",
    "github":   lambda u: f"https://github.com/{u}",
    "youtube":  lambda u: f"https://www.youtube.com/@{u}",
    "tiktok":   lambda u: f"https://www.tiktok.com/@{u}",
}

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) HandleCheck/1.0"

async def fetch(session: aiohttp.ClientSession, url: str) -> tuple[int|None, str]:
    """Hace GET con aiohttp y retorna (status, texto) o (None, error).

    Usamos un User-Agent fijo y permitimos redirects. Maneja excepciones
    devolviendo None para status y el mensaje de error como texto.
    """
    try:
        async with session.get(url, headers={"User-Agent": UA}, allow_redirects=True, timeout=20) as r:
            txt = await r.text(errors="ignore")
            return r.status, txt
    except Exception as e:
        return None, str(e)

def interpret(platform: str, status: int|None, text: str) -> str:
    """Interpreta si un handle parece disponible para cada plataforma.

    - GitHub/IG/YouTube/TikTok: 404 => available; otro => maybe_taken
    - X: si el HTML contiene "This account doesn't exist" => available
    """
    if status is None:
        return "unknown"
    if platform in ("github","instagram","youtube","tiktok"):
        return "available" if status == 404 else "maybe_taken"
    if platform == "x":
        # X no siempre da 404; buscar cadena canónica
        if ("This account doesn\u2019t exist" in text) or ("This account doesn't exist" in text):
            return "available"
        return "maybe_taken"
    return "unknown"

def valid_for_all(u: str) -> bool:
    # Solo letras/números, 3–15 (preferimos >=5)
    return bool(re.fullmatch(r"[a-z0-9]{3,15}", u))

async def check_handle(session: aiohttp.ClientSession, u: str) -> tuple[str, dict]:
    res = {}
    for p, make in PLATFORMS.items():
        status, txt = await fetch(session, make(u))
        res[p] = interpret(p, status, txt)
    res["score"] = sum(1 for p in ("x","instagram","github","youtube","tiktok") if res[p]=="available")
    return u, res

async def run(handles: list[str]) -> list[tuple[str, dict]]:
    """Chequea una lista de handles en paralelo y retorna resultados.

    Conexiones limitadas para no abusar. Retorna [(handle, dict_estado), ...].
    """
    connector = aiohttp.TCPConnector(limit=20, ttl_dns_cache=300)
    timeout = aiohttp.ClientTimeout(total=None)
    async with aiohttp.ClientSession(connector=connector, timeout=timeout) as session:
        tasks = [check_handle(session, h) for h in handles]
        return await asyncio.gather(*tasks)

def save_csv(rows: list[tuple[str, dict]], path="availability.csv"):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["handle","x","instagram","github","youtube","tiktok","score","checked_at"])
        now = datetime.utcnow().isoformat(timespec="seconds")+"Z"
        for h, r in rows:
            w.writerow([h, r["x"], r["instagram"], r["github"], r["youtube"], r["tiktok"], r["score"], now])

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", help="Archivo con 1 handle por línea", default=None)
    parser.add_argument("--gen", action="store_true", help="Generar 500 variantes adicionales")
    parser.add_argument("--subset", type=int, default=None, help="Chequea solo los primeros N")
    parser.add_argument("--output", default="availability.csv", help="Ruta del CSV de salida (por defecto availability.csv)")
    parser.add_argument("--quiet", action="store_true", help="No imprimir resumen en consola")
    parser.add_argument("--dry-run", action="store_true", help="No hace requests; sólo lista handles que se chequearían")
    args = parser.parse_args()

    handles = [h.strip().lower() for h in SEEDS if valid_for_all(h)]
    if args.file:
        with open(args.file, "r", encoding="utf-8") as f:
            for ln in f:
                h = ln.strip().lower()
                if valid_for_all(h):
                    handles.append(h)

    # Generación opcional (500 adicionales, estilo de tus ejemplos)
    if args.gen:
        bases = ["l","x","v","z","k","q"]
        sent = list("cxvzqkjywnmrtpsdghbfiuoa") + list("170953")
        for b in bases:
            for s in sent:
                handles.append(odd_one_out(b, s, 15))
        pairs = [("l","c"),("l","x"),("x","v"),("v","z"),("z","q"),("k","x"),("y","x"),("w","x")]
        for a,b in pairs:
            handles.append(alternating(a,b,15))
            for d in "0123456789":
                h = alternating(a,b,14) + d
                handles.append(h)
        for a in "zxkvqy":
            for d in "079318":
                handles.append(pal_digit(a,d))
        # dedup + filtro
        handles = [h for h in dict.fromkeys(handles) if valid_for_all(h)]

    if args.subset:
        handles = handles[:args.subset]

    if not handles:
        raise SystemExit("No hay handles válidos para chequear.")

    if args.dry_run:
        for h in handles:
            print(h)
        print(f"\n(DRY-RUN) Se generarían {len(handles)} solicitudes.")
        raise SystemExit(0)

    # Ejecutar
    results = asyncio.run(run(handles))

    # Ordenar por score (más “available” primero) y luego por longitud asc.
    results.sort(key=lambda t: (-t[1]["score"], len(t[0]), t[0]))

    # Imprimir resumen
    if not args.quiet:
        for h, r in results:
            print(f"{h:15s} | X:{r['x']:<12} IG:{r['instagram']:<12} GH:{r['github']:<12} YT:{r['youtube']:<12} TK:{r['tiktok']:<12} score:{r['score']}")

    save_csv(results, path=args.output)
    print(f"\nCSV: {args.output}")
