#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""Organizador de fuentes con fases guiadas.

Modes:
- Interactive: solicita rutas y acciones deseadas con previsualizaciones.
- CLI: `organize_fonts_index.py --src <ruta> [--dst <ruta>]` con confirmaciones.

Dependencies: fontTools, rich (opcional), InquirerPy (opcional), tqdm.
"""

import os, sys, re, csv, shutil, tempfile, hashlib
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import argparse
from dataclasses import dataclass

# ===== UI opcional =====
USE_RICH = False
try:
    from rich.console import Console
    from rich.table import Table
    from rich.progress import Progress, BarColumn, TextColumn, TimeElapsedColumn, TimeRemainingColumn
    from rich.tree import Tree
    console = Console()
    USE_RICH = True
except Exception:
    console = None

USE_INQUIRER = False
try:
    from InquirerPy import inquirer
    USE_INQUIRER = True
except Exception:
    pass

# ===== Fonts =====
from fontTools.ttLib import TTFont, TTCollection

SUPPORTED_EXT = {".ttf", ".otf", ".ttc", ".otc"}
WEIGHT_BUCKETS = [(100,"Thin"),(200,"ExtraLight"),(300,"Light"),(400,"Regular"),
                  (500,"Medium"),(600,"SemiBold"),(700,"Bold"),(800,"ExtraBold"),(900,"Black")]
CSV_HEADERS = ["SourcePath","Destinations","Family","Subfamily","FullName",
               "StyleClass","StyleLabel","Weight","Variable","Axes","Scripts","WidthClass",
               "FileName","Keep","ArchivePath","Reason","Operation","ExactHash","GroupId","CollisionStrategy"]

SCRIPT_BLOCKS = {
    "Latin": [(0x0020,0x024F)], "Greek":[(0x0370,0x03FF)], "Cyrillic":[(0x0400,0x052F)],
    "Arabic":[(0x0600,0x06FF)], "Hebrew":[(0x0590,0x05FF)], "Devanagari":[(0x0900,0x097F)],
    "Thai":[(0x0E00,0x0E7F)], "Hangul":[(0x1100,0x11FF),(0xAC00,0xD7AF)], "CJK":[(0x3400,0x9FFF)]
}


@dataclass
class PipelineOptions:
    """Describe las preferencias elegidas por el usuario para el pipeline."""

    rename: bool = False
    move_style: bool = False
    copy_flat: bool = False
    dedupe_best: bool = False
    dedupe_exact: bool = False
    in_place_mode: bool = False
    material_action: str = "copy"
    collision_strategy: str = ""
    archive_in_src: bool = False

    @classmethod
    def from_selection(cls, selection: List[str]) -> "PipelineOptions":
        opts = cls(
            rename="rename" in selection,
            move_style="move_style" in selection,
            copy_flat="copy_flat" in selection,
            dedupe_best="dedupe_best" in selection,
            dedupe_exact="dedupe_exact" in selection,
            in_place_mode="rename_archive_in_place" in selection,
        )
        opts.apply_in_place_defaults()
        return opts

    def apply_in_place_defaults(self) -> None:
        """Ajusta banderas cuando el modo in-place está activo."""

        if not self.in_place_mode:
            return

        self.dedupe_exact = True
        self.move_style = False
        self.copy_flat = False
        if not self.rename:
            self.rename = True

    def resolve_exclusive_outputs(self) -> Optional[str]:
        """Detecta conflicto entre mover por estilo y copiar plano."""

        if self.move_style and self.copy_flat:
            return "both"
        return None

    def description_lines(self) -> List[str]:
        """Genera una descripción legible de los pasos seleccionados."""

        lines = []
        if self.dedupe_exact:
            lines.append("Fase A · Deduplicación exacta por hash")
        if self.dedupe_best:
            lines.append("Fase B · Selección de mejor versión por familia")
        if self.rename:
            target = "in-place" if self.in_place_mode else "destino"
            lines.append(f"Fase C · Renombrado y preparación de archivos ({target})")
        if self.move_style:
            lines.append("Salida organizada por StyleClass")
        if self.copy_flat:
            lines.append("Salida plana en carpeta destino")
        if self.in_place_mode:
            lines.append("Modo in-place: renombrado en origen y archivo de duplicados")
        else:
            lines.append(f"Materialización: {self.material_action}")
        return lines


# ===== Helpers FS/UI =====
def safe_name(s: str) -> str:
    s = (s or "").strip().replace("\x00","")
    s = re.sub(r"[\\/:*?\"<>|]+", "_", s)
    s = re.sub(r"\s+", " ", s)
    return s or "Unknown"

def ensure_dir(p: Path):
    p.mkdir(parents=True, exist_ok=True)

def _warn(msg: str):
    if USE_RICH: console.print(f"[red]WARN:[/red] {msg}")
    else: print(f"WARN: {msg}")

def input_path(prompt: str, must_exist=True) -> Path:
    while True:
        if USE_RICH: console.print(f"[bold]{prompt}[/bold]")
        else: print(prompt)
        p = input("> ").strip().strip('"')
        path = Path(p).expanduser()
        if must_exist and not path.exists():
            (console.print(f"[red]No existe:[/red] {path}") if USE_RICH else print(f"No existe: {path}"))
            continue
        return path

def confirm(msg: str) -> bool:
    if USE_RICH: console.print(f"[bold yellow]{msg} (y/N)[/bold yellow]")
    else: print(f"{msg} (y/N)")
    return input("> ").strip().lower() in {"y","yes","s","si","sí"}

def checkbox_prompt() -> List[str]:
    opts = [
        {"name": "Renombrar archivos (Family - Weight (- Italic).ext)", "value": "rename"},
        {"name": "Mover a carpeta por StyleClass", "value": "move_style"},
        {"name": "Copiar a carpeta plana (sin subcarpetas)", "value": "copy_flat"},
        {"name": "Deduplicar por familia (mejor versión)", "value": "dedupe_best"},
        {"name": "Detectar duplicados exactos (hash) y archivar", "value": "dedupe_exact"},
        {"name": "Solo renombrar y archivar duplicados (in-place)", "value": "rename_archive_in_place"},
    ]
    if USE_INQUIRER:
        return inquirer.checkbox(
            message="¿Qué deseas hacer?",
            choices=opts,
            instruction="↑/↓ mover, Espacio marcar, Enter continuar",
            transformer=lambda r: ", ".join(r) if r else "Ninguna"
        ).execute()
    # Fallback Y/N
    if USE_RICH: console.print("[yellow]No se encontró InquirerPy. Usaré preguntas Sí/No.[/yellow]")
    else: print("No se encontró InquirerPy. Usaré preguntas Sí/No.")
    selected = []
    for k,v in [(o["value"], o["name"]) for o in opts]:
        ans = input(f"{v}? (y/N) > ").strip().lower()
        if ans in {"y","yes","s","si","sí"}: selected.append(k)
    return selected

def choose_materialization() -> str:
    choices = ["copy","move","hardlink","symlink"]
    if USE_INQUIRER:
        return inquirer.select(message="Acción de materialización:", choices=choices, default="copy").execute()
    print("Acción de materialización (copy/move/hardlink/symlink) [copy]:")
    v = input("> ").strip().lower() or "copy"
    return v if v in choices else "copy"

def choose_collision_strategy() -> str:
    choices = [
        ("Desambiguar con tags (TT/CFF/CFF2, Var, TTC#)", "disambiguate"),
        ("Archivar extras (mejor versión)", "archive_best")
    ]
    if USE_INQUIRER:
        return inquirer.select(
            message="Colisiones de renombrado detectadas: elige estrategia",
            choices=choices,
            default="disambiguate"
        ).execute()
    print("Colisiones de renombrado: 'disambiguate' (por defecto) o 'archive_best':")
    v = (input("> ").strip().lower() or "disambiguate")
    return v if v in ("disambiguate","archive_best") else "disambiguate"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Organizador de fuentes con priorización de fases y plan visible."
    )
    parser.add_argument("--src", help="(opcional) carpeta origen")
    parser.add_argument("--dst", help="(opcional) carpeta destino (ignorada si se usa modo in-place)")
    return parser.parse_args()


def print_intro():
    if USE_RICH:
        console.rule("[bold]Organizador de Tipografías[/bold]")
        console.print(
            "Renombrar | Mover por Style | Copiar plano | Dedupe exacto | Dedupe mejor versión |"
            " Modo in-place | Colisión: desambiguar o archivar | Backup+Rollback."
        )
    else:
        print("=== Organizador de Tipografías ===")


def resolve_source_path(cli_value: Optional[str]) -> Path:
    if cli_value:
        src = Path(cli_value).expanduser()
        if not src.exists():
            raise SystemExit(f"No existe la carpeta origen: {src}")
        return src
    return input_path("1) Carpeta ORIGEN (.ttf/.otf/.ttc/.otc):")


def resolve_destination_path(cli_value: Optional[str], options: PipelineOptions, src: Path) -> Path:
    if options.in_place_mode:
        if cli_value:
            _warn("Se ignora --dst porque el modo in-place renombra en la carpeta origen.")
        return src

    if cli_value:
        dst = Path(cli_value).expanduser()
    else:
        dst = input_path("2) Carpeta DESTINO (se creará si no existe):", must_exist=False)

    ensure_dir(dst)
    return dst


def collect_pipeline_options() -> PipelineOptions:
    if USE_RICH:
        console.rule("[bold]Opciones[/bold]")
    else:
        print("=== Opciones ===")

    selection = checkbox_prompt()
    options = PipelineOptions.from_selection(selection)

    if options.resolve_exclusive_outputs():
        if USE_INQUIRER:
            choice = inquirer.select(
                message="Mover por Style y Copiar plano son excluyentes. Elige destino principal:",
                choices=[("Organizar por StyleClass", "style"), ("Copia plana", "flat")],
                default="flat"
            ).execute()
        else:
            print("Mover por Style y Copiar plano son excluyentes. Escribe 'style' o 'flat' [flat]:")
            choice = (input("> ").strip().lower() or "flat")
        if choice == "style":
            options.copy_flat = False
        else:
            options.move_style = False

    if not options.in_place_mode:
        options.material_action = choose_materialization()
    else:
        options.material_action = "copy"

    return options


def summarize_options(options: PipelineOptions, base_output: Path) -> None:
    lines = options.description_lines()
    location_line = (
        f"Carpeta de trabajo: {base_output}"
        if options.in_place_mode else f"Destino base: {base_output}"
    )
    if USE_RICH:
        tree = Tree("[bold]Pipeline seleccionado[/bold]")
        tree.add(location_line)
        for line in lines:
            tree.add(line)
        console.print(tree)
    else:
        print("=== Pipeline seleccionado ===")
        print(f"- {location_line}")
        for line in lines:
            print(f"- {line}")


# ===== Font metadata =====
def get_name(font: TTFont, name_id: int) -> Optional[str]:
    if "name" not in font: return None
    for r in font["name"].names:
        if r.nameID == name_id:
            try: return r.toUnicode()
            except: pass
    return None

def best_family(font: TTFont) -> str:
    return (get_name(font,16) or get_name(font,1) or "Unknown").strip()

def best_subfamily(font: TTFont) -> str:
    return (get_name(font,17) or get_name(font,2) or "Regular").strip()

def full_name(font: TTFont) -> str:
    return (get_name(font,4) or (best_family(font)+" "+best_subfamily(font))).strip()

def is_variable(font: TTFont) -> bool:
    return "fvar" in font

def variable_axes(font: TTFont):
    if not is_variable(font): return []
    return [a.axisTag for a in font["fvar"].axes]

def weight_from_os2(font: TTFont) -> int:
    try: return int(font["OS/2"].usWeightClass)
    except: return 400

def width_from_os2(font: TTFont) -> int:
    try: return int(font["OS/2"].usWidthClass)
    except: return 5

def italic_flag(font: TTFont) -> bool:
    try: return bool(font["head"].macStyle & 0b10)
    except:
        try: return float(font["post"].italicAngle) != 0.0
        except: return False

def weight_label(val: int) -> str:
    return min(WEIGHT_BUCKETS, key=lambda x: abs(x[0]-val))[1]

def style_label(font: TTFont) -> str:
    sub = best_subfamily(font).lower()
    w = weight_label(weight_from_os2(font))
    parts = [w]
    if "condensed" in sub or "narrow" in sub: parts.append("Condensed")
    if italic_flag(font) or "italic" in sub: parts.append("Italic")
    return " ".join(parts) or "Regular"

def classify_style(font: TTFont, fam: str) -> str:
    try:
        pan = font["OS/2"].panose
        if getattr(pan,"bProportion",0) == 9: return "Mono"
        ft = getattr(pan,"bFamilyType",0); serif = getattr(pan,"bSerifStyle",0)
        if ft == 2: return "Serif" if 2 <= serif <= 11 else "Sans"
        if ft == 3: return "Script"
        if ft == 4: return "Display"
        if ft == 5: return "Blackletter"
    except: pass
    fam_l = (fam or "").lower()
    kws = {"Mono":["mono","monospace","code","console"], "Serif":["serif","slab"],
           "Script":["script","hand","brush","callig"], "Blackletter":["blackletter","fraktur","gothic"],
           "Display":["display","poster","stencil","decor","impact"]}
    for cls, words in kws.items():
        if any(w in fam_l for w in words): return cls
    return "Sans"

def detect_scripts(font: TTFont):
    try:
        cmap = font.getBestCmap() or {}
        cps = set(cmap.keys())
        scripts = []
        for name, ranges in SCRIPT_BLOCKS.items():
            for a,b in ranges:
                cnt = sum(1 for cp in cps if a <= cp <= b)
                if cnt >= 10: scripts.append(name); break
        if not scripts and any(0x0041 <= cp <= 0x007A for cp in cps):
            scripts.append("Latin")
        return scripts or ["Unknown"]
    except:
        return ["Unknown"]

def open_font_any(path: Path):
    ext = path.suffix.lower()
    if ext in {".ttc",".otc"}:
        return TTCollection(str(path)), True
    return TTFont(str(path), lazy=True), False

# ===== Datos del escaneo =====
class FontEntry:
    def __init__(self, src: Path, fam: str, sub: str, full: str, meta: Dict[str,str], ttc_index: Optional[int]=None):
        self.src = src
        self.family = fam
        self.subfamily = sub
        self.fullname = full + (f" (TTC#{ttc_index})" if ttc_index is not None else "")
        self.meta = meta
        self.dest: List[Path] = []
        self.new_filename: Optional[str] = None
        self.keep: bool = True
        self.reason: str = "kept"
        self.archive_path: Optional[Path] = None
        self.operation: str = "copy"   # copy | move | hardlink | symlink | rename_in_place | move_to_archive
        self.exact_hash: Optional[str] = None
        self.dup_group: Optional[str] = None
        self.collision_strategy: str = ""  # disambiguate | archive_best | ""

# ===== Escaneo =====
def scan_fonts(src: Path) -> List[FontEntry]:
    files = [p for p in src.rglob("*") if p.is_file() and p.suffix.lower() in SUPPORTED_EXT]
    if not files: raise SystemExit("No se encontraron fuentes en el origen.")
    entries: List[FontEntry] = []
    if USE_RICH:
        with Progress(TextColumn("{task.description}"), BarColumn(), TextColumn("{task.completed}/{task.total}"),
                      TimeElapsedColumn(), TimeRemainingColumn(), console=console) as progress:
            t = progress.add_task("Analizando metadatos", total=len(files))
            for f in files:
                _scan_file(f, entries)
                progress.update(t, advance=1)
    else:
        for f in files: _scan_file(f, entries)
    return entries

def _scan_file(f: Path, entries: List[FontEntry]):
    try:
        opened, is_coll = open_font_any(f)
    except Exception as e:
        _warn(f"No se pudo abrir {f.name}: {e}")
        return
    def handle(font: TTFont, idx=None):
        try:
            fam = best_family(font); sub = best_subfamily(font); full = full_name(font)
            meta = {
                "StyleClass": classify_style(font, fam),
                "StyleLabel": style_label(font),
                "Variable": "Variable" if is_variable(font) else "Static",
                "Axes": ",".join(variable_axes(font)) if is_variable(font) else "",
                "Weight": weight_label(weight_from_os2(font)),
                "Scripts": "+".join(detect_scripts(font)),
                "WidthClass": str(width_from_os2(font))
            }
            entries.append(FontEntry(f, fam, sub, full, meta, idx))
        except Exception as e:
            _warn(f"Metadatos inválidos en {f.name}: {e}")
    if isinstance(opened, TTCollection):
        for i, font in enumerate(opened.fonts): handle(font, i)
        try: opened.close()
        except: pass
    else:
        handle(opened)
        try: opened.close()
        except: pass

# ===== Utilidades de “flavor” y hash =====
def flavor_kind(p: Path) -> str:
    f = TTFont(str(p), lazy=True)
    try:
        if "CFF2" in f: return "CFF2"
        if "CFF " in f or "CFF" in f: return "CFF"
        return "TT"
    finally:
        try: f.close()
        except: pass

def is_variable_entry(e: 'FontEntry') -> bool:
    return e.meta.get("Variable") == "Variable"

def sha1_file(p: Path, bufsize: int = 1024*1024) -> str:
    h = hashlib.sha1()
    with p.open("rb") as f:
        while True:
            b = f.read(bufsize)
            if not b: break
            h.update(b)
    return h.hexdigest()

# ===== Fase A: duplicados exactos =====
def detect_exact_duplicates(entries: List[FontEntry]) -> Tuple[int, int]:
    groups: Dict[str, List[FontEntry]] = {}
    if USE_RICH:
        with Progress(TextColumn("{task.description}"), BarColumn(), TextColumn("{task.completed}/{task.total}"),
                      TimeElapsedColumn(), TimeRemainingColumn(), console=console) as progress:
            t = progress.add_task("Calculando hashes (SHA-1)", total=len(entries))
            for e in entries:
                try:
                    h = sha1_file(e.src)
                except Exception as ex:
                    _warn(f"Hash falló: {e.src} :: {ex}")
                    h = None
                e.exact_hash = h
                if h:
                    groups.setdefault(h, []).append(e)
                progress.update(t, advance=1)
    else:
        for e in entries:
            try:
                h = sha1_file(e.src)
            except Exception as ex:
                _warn(f"Hash falló: {e.src} :: {ex}")
                h = None
            e.exact_hash = h
            if h:
                groups.setdefault(h, []).append(e)

    dup_groups = 0
    archived = 0
    for i, (h, g) in enumerate(groups.items(), start=1):
        if len(g) <= 1: continue
        dup_groups += 1
        keep_one = min(g, key=lambda x: (x.src.stat().st_size, -x.src.stat().st_mtime))
        for e in g:
            e.dup_group = f"G{i}"
            if e is keep_one:
                e.keep = True
                e.reason = "exact_keep"
            else:
                e.keep = False
                e.reason = "exact_duplicate"
                archived += 1
    return dup_groups, archived

# ===== Fase B: dedupe por mejor versión =====
def canonical_style_key(e: FontEntry) -> Tuple[str,str,str]:
    italic = "Italic" in e.meta["StyleLabel"]
    return (e.family, e.meta["Weight"], "Italic" if italic else "Roman")

def pick_best(entries: List[FontEntry]) -> Tuple[FontEntry, List[Tuple[FontEntry,str]]]:
    scored = []
    for e in entries:
        var = is_variable_entry(e)
        kind = flavor_kind(e.src)
        if var and kind == "TT": base = 100
        elif var and kind == "CFF2": base = 95
        elif not var and kind == "TT": base = 80
        elif not var and kind in ("CFF","CFF2"): base = 70
        else: base = 60
        size = e.src.stat().st_size
        mtime = e.src.stat().st_mtime
        scored.append((base, size, mtime, e))
    scored.sort(key=lambda x: (-x[0], x[1], -x[2]))
    best = scored[0][3]
    discarded = [(t[3], "best_downgrade") for t in scored[1:]]
    return best, discarded

def apply_dedupe_best(entries: List[FontEntry]) -> Tuple[int,int,int]:
    from collections import defaultdict
    groups: Dict[Tuple[str,str,str], List[FontEntry]] = defaultdict(list)
    for e in entries:
        groups[canonical_style_key(e)].append(e)
    total_groups = len(groups)
    kept = arch = 0
    for _, group in groups.items():
        alive = [e for e in group if e.reason != "exact_duplicate"]
        if not alive:
            e0 = group[0]; e0.keep = True; e0.reason = "revived_singleton"; kept += 1
            for e in group[1:]:
                e.keep = False; e.reason = "exact_duplicate"; arch += 1
            continue
        if len(alive) == 1:
            e = alive[0]; e.keep = True
            if e.reason == "kept": e.reason = "unique_style"
            kept += 1
            continue
        best, discards = pick_best(alive)
        best.keep = True
        if best.reason in ("kept","unique_style","exact_keep"):
            best.reason = "best"
        kept += 1
        for d, why in discards:
            d.keep = False
            if d.reason != "exact_duplicate":
                d.reason = why
            arch += 1
    return total_groups, kept, arch

# ===== Nombres base =====
def compute_new_filename(e: FontEntry) -> str:
    parts = [e.family, e.meta["Weight"]]
    if "Italic" in e.meta["StyleLabel"]: parts.append("Italic")
    stem = " - ".join([safe_name(p) for p in parts])
    return f"{stem}{e.src.suffix.lower()}"

def disambiguation_tag(e: FontEntry) -> str:
    kind = flavor_kind(e.src)  # TT/CFF/CFF2
    tag = kind
    if is_variable_entry(e):
        tag += " Var"
    # TTC index en el fullname (si procede) -> detectar con regex
    m = re.search(r"\(TTC#(\d+)\)", e.fullname)
    if m:
        tag += f" TTC{m.group(1)}"
    return tag

# ===== Fase C (plan) =====
def plan_materialization(
    entries: List[FontEntry],
    src_root: Path,
    dst_root: Path,
    options: PipelineOptions
):
    for e in entries:
        if not e.keep and e.reason in ("exact_duplicate", "exact_keep_dropped"):
            arch_base = src_root if options.in_place_mode or options.archive_in_src else dst_root
            arch = arch_base / "_Archive" / safe_name(e.family) / e.src.name
            e.dest = [arch]
            e.archive_path = arch
            e.operation = "move_to_archive" if options.in_place_mode else "copy"
            e.new_filename = e.src.name
            continue

        filename = (compute_new_filename(e) if options.rename and e.keep else e.src.name)
        e.new_filename = filename

        if options.in_place_mode:
            if e.keep:
                e.dest = [e.src.with_name(filename)]
                e.operation = "rename_in_place"
            else:
                arch = src_root / "_Archive" / safe_name(e.family) / e.src.name
                e.dest = [arch]
                e.archive_path = arch
                e.operation = "move_to_archive"
            continue

        if not e.keep:
            arch_base = dst_root if not options.archive_in_src else src_root
            arch = arch_base / "_Archive" / safe_name(e.family) / e.src.name
            e.dest = [arch]
            e.archive_path = arch
            e.operation = "copy"
            continue

        if options.move_style and not options.copy_flat:
            out = dst_root / "_ByStyleClass" / e.meta["StyleClass"] / safe_name(e.family) / filename
        else:
            out = dst_root / filename
        e.dest = [out]
        e.operation = "copy"

# ===== Resolución de colisiones de renombrado =====
def resolve_rename_collisions(entries: List[FontEntry], in_place_mode: bool, collision_strategy: str):
    """
    Detecta colisiones de nombre objetivo y las resuelve según estrategia:
      - disambiguate: añade tags (TT/CFF/CFF2, Var, TTC#) al nombre
      - archive_best: conserva 1 (mejor versión) y archiva el resto
    """
    # 1) Recolectar objetivos por carpeta destino y nombre
    from collections import defaultdict
    buckets: Dict[Tuple[Path,str], List[FontEntry]] = defaultdict(list)

    def key_for(e: FontEntry) -> Optional[Tuple[Path,str]]:
        if not e.keep and e.operation != "move_to_archive":
            return None
        if e.operation == "move_to_archive":
            return None  # no renombra, archiva con nombre original
        dest = e.dest[0]
        return (dest.parent, dest.name)

    for e in entries:
        k = key_for(e)
        if k: buckets[k].append(e)

    # 2) Resolver colisiones
    for (parent, name), group in list(buckets.items()):
        if len(group) <= 1:
            continue

        if collision_strategy == "archive_best":
            # elegir la mejor y archivar el resto
            best, discards = pick_best(group)
            for d, _ in discards:
                d.keep = False
                d.reason = "rename_collision_archive"
                # re-planificar: mover a _Archive (in-place u out)
                if in_place_mode:
                    arch = d.src.parent / "_Archive" / safe_name(d.family) / d.src.name
                    d.dest = [arch]; d.archive_path = arch; d.operation = "move_to_archive"
                else:
                    arch = (parent.parent if parent.name != "_ByStyleClass" else parent.parents[3]) / "_Archive" / safe_name(d.family) / d.src.name
                    d.dest = [arch]; d.archive_path = arch; d.operation = "copy"
            best.collision_strategy = "archive_best"
            continue

        # disambiguate (por defecto)
        for idx, e in enumerate(group, start=1):
            tag = disambiguation_tag(e)
            base, ext = os.path.splitext(e.dest[0].name)
            # Evita duplicar tag si ya está
            if f"({tag})" not in base:
                new_name = f"{base} ({tag}){ext}"
            else:
                new_name = e.dest[0].name
            e.dest[0] = e.dest[0].with_name(new_name)
            e.new_filename = new_name
            e.collision_strategy = "disambiguate"

# ===== FS helpers =====
def unique_target(path: Path) -> Path:
    if not path.exists():
        return path
    stem = path.stem
    suffix = path.suffix
    parent = path.parent
    i = 1
    while True:
        cand = parent / f"{stem} ({i}){suffix}"
        if not cand.exists():
            return cand
        i += 1

def link_or_copy(src: Path, dst: Path, action: str):
    ensure_dir(dst.parent)
    if dst.exists():
        return
    if action == "symlink":
        os.symlink(src, dst)
    elif action == "hardlink":
        os.link(src, dst)
    elif action == "move":
        shutil.move(str(src), str(dst))
    else:
        shutil.copy2(str(src), str(dst))

# ===== Backup / Rollback =====
def make_backup(entries: List[FontEntry], src_root: Path) -> Path:
    tmpdir = Path(tempfile.mkdtemp(prefix="_font_backup_"))
    listed = set()
    for e in entries:
        if e.src.exists() and e.src.is_file() and e.src.suffix.lower() in SUPPORTED_EXT:
            try:
                rel = e.src.relative_to(src_root)
            except ValueError:
                rel = Path(e.src.name)
            backup_path = tmpdir / rel
            if str(e.src) in listed: continue
            ensure_dir(backup_path.parent)
            shutil.copy2(e.src, backup_path)
            listed.add(str(e.src))
    return tmpdir

def rollback_from_backup(backup_dir: Path, src_root: Path):
    for p in backup_dir.rglob("*"):
        if p.is_file():
            rel = p.relative_to(backup_dir)
            target = src_root / rel
            ensure_dir(target.parent)
            shutil.copy2(p, target)

# ===== Preview =====
def preview_duplicates_exact(entries: List[FontEntry]):
    groups: Dict[str, List[FontEntry]] = {}
    for e in entries:
        if e.exact_hash:
            groups.setdefault(e.exact_hash, []).append(e)
    dup_groups = {h: g for h,g in groups.items() if len(g) > 1}
    if not dup_groups:
        (console.print("[green]No hay duplicados exactos.[/green]") if USE_RICH else print("No hay duplicados exactos."))
        return
    if USE_RICH:
        console.rule("[bold]Duplicados exactos detectados[/bold]")
        t = Table()
        t.add_column("Grupo", style="cyan")
        t.add_column("SHA-1", overflow="fold")
        t.add_column("Archivos")
        for i, (h, g) in enumerate(dup_groups.items(), start=1):
            files = "\n".join(str(x.src.name) for x in g)
            t.add_row(f"G{i}", h, files)
        console.print(t)
    else:
        print("=== Duplicados exactos ===")
        for i, (h, g) in enumerate(dup_groups.items(), start=1):
            print(f"Grupo G{i} ({h}):")
            for x in g:
                print("  -", x.src.name)

def preview_plan(entries: List[FontEntry], base: Path, title: str, limit: int=200):
    kept = [e for e in entries if e.keep]
    arch = [e for e in entries if not e.keep]
    if USE_RICH:
        console.rule(f"[bold]{title}[/bold] → {base}")
        t1 = Table(title="Kept")
        for col in ["Operation","Family","Weight","Variable","From → To","Collision"]:
            t1.add_column(col, overflow="fold")
        for e in kept[:limit]:
            t1.add_row(e.operation, e.family, e.meta["Weight"], e.meta["Variable"],
                       f"{e.src.name} → {e.dest[0].name}", e.collision_strategy or "")
        console.print(t1)
        t2 = Table(title="Archived")
        for col in ["Reason","From → ArchiveDest"]:
            t2.add_column(col, overflow="fold")
        for e in arch[:limit]:
            t2.add_row(e.reason, f"{e.src.name} → {e.dest[0]}")
        console.print(t2)
        if len(kept) > limit or len(arch) > limit:
            console.print(f"[dim]Mostrando {min(limit, len(kept))}/{len(kept)} kept y {min(limit, len(arch))}/{len(arch)} archived…[/dim]")
    else:
        print(f"{title} → {base}")
        print("=== Kept ===")
        for e in kept[:50]:
            print(f"- {e.operation}: {e.family} {e.meta['Weight']} :: {e.src.name} -> {e.dest[0].name} [{e.collision_strategy}]")
        print("=== Archived ===")
        for e in arch[:50]:
            print(f"- {e.reason}: {e.src.name} -> {e.dest[0]}")

# ===== Fase C: ejecución con prioridad =====
def execute(entries: List[FontEntry], simulate: bool, action: str):
    prio = {"move_to_archive": 0, "rename_in_place": 1}
    def op_key(e: FontEntry):
        return prio.get(e.operation, 2)

    ops = []
    for e in entries:
        for d in e.dest:
            ops.append((op_key(e), e, d))
    ops.sort(key=lambda x: x[0])

    total_ops = len(ops)
    done = 0; errors = 0

    prog_ctx = None
    if USE_RICH:
        prog_ctx = Progress(TextColumn("{task.description}"), BarColumn(),
                            TextColumn("{task.completed}/{task.total}"),
                            TimeElapsedColumn(), TimeRemainingColumn(), console=console)
        prog_ctx.start()
        task = prog_ctx.add_task(("Simulando" if simulate else "Procesando"), total=total_ops)

    try:
        for _, e, d in ops:
            try:
                ensure_dir(d.parent)
                if not simulate:
                    target = unique_target(d)
                    if e.operation == "move_to_archive":
                        shutil.move(str(e.src), str(target))
                        e.archive_path = target
                        e.src = target
                    elif e.operation == "rename_in_place":
                        if e.src.resolve() != target.resolve():
                            shutil.move(str(e.src), str(target))
                            e.src = target
                    else:
                        link_or_copy(e.src, target, action)
                done += 1
            except Exception as ex:
                errors += 1
                _warn(f"{e.operation} fallo para {e.src.name} -> {d} :: {ex}")
            if prog_ctx:
                prog_ctx.update(task, advance=1)
    finally:
        if prog_ctx: prog_ctx.stop()
    return done, errors

# ===== CSV =====
def write_csv(entries: List[FontEntry], dst: Path):
    ensure_dir(dst)
    csv_path = dst / "_font_index.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CSV_HEADERS)
        w.writeheader()
        for e in entries:
            row = {
                "SourcePath": str(e.src),
                "Destinations": " | ".join(str(p) for p in e.dest),
                "Family": e.family, "Subfamily": e.subfamily, "FullName": e.fullname,
                "StyleClass": e.meta["StyleClass"], "StyleLabel": e.meta["StyleLabel"], "Weight": e.meta["Weight"],
                "Variable": e.meta["Variable"], "Axes": e.meta["Axes"], "Scripts": e.meta["Scripts"],
                "WidthClass": e.meta["WidthClass"], "FileName": e.new_filename or e.src.name,
                "Keep": "Yes" if e.keep else "No",
                "ArchivePath": str(e.archive_path) if e.archive_path else "",
                "Reason": e.reason,
                "Operation": e.operation,
                "ExactHash": e.exact_hash or "",
                "GroupId": e.dup_group or "",
                "CollisionStrategy": e.collision_strategy or ""
            }
            w.writerow(row)
    return csv_path

# ===== Main =====
def main():
    args = parse_args()
    print_intro()

    src = resolve_source_path(args.src)

    if USE_RICH:
        console.rule("[bold]Escaneo[/bold]")
    else:
        print("=== Escaneo ===")
    entries = scan_fonts(src)

    options = collect_pipeline_options()
    dst = resolve_destination_path(args.dst, options, src)
    output_base = src if options.in_place_mode else dst
    summarize_options(options, output_base)

    # === Fase A: Duplicados exactos ===
    if options.dedupe_exact or options.in_place_mode:
        if USE_RICH:
            console.rule("[bold]Fase A — Duplicados exactos[/bold]")
        else:
            print("=== Fase A — Duplicados exactos ===")
        gcount, archived = detect_exact_duplicates(entries)
        msg = f"Grupos exactos: {gcount} | Marcados para archivar: {archived}"
        (console.print(f"[cyan]{msg}[/cyan]") if USE_RICH else print(msg))
        preview_duplicates_exact(entries)

    # === Fase B: Mejor versión ===
    if options.dedupe_best:
        if USE_RICH:
            console.rule("[bold]Fase B — Dedupe por mejor versión[/bold]")
        else:
            print("=== Fase B — Dedupe por mejor versión ===")
        total_groups, kept_cnt, arch_cnt = apply_dedupe_best(entries)
        msg = f"Grupos estilo: {total_groups} | Kept: {kept_cnt} | Archived: {arch_cnt}"
        (console.print(f"[cyan]{msg}[/cyan]") if USE_RICH else print(msg))

    # === Fase C: Plan de materialización/renombrado ===
    if USE_RICH:
        console.rule("[bold]Fase C — Plan de operaciones[/bold]")
        console.print("[dim]Prioridad: 1) move_to_archive  2) rename_in_place  3) copy/move/hardlink/symlink[/dim]")
    else:
        print("=== Fase C — Plan de operaciones ===")
        print("Prioridad: 1) move_to_archive  2) rename_in_place  3) copy/move/hardlink/symlink")

    plan_materialization(entries, src_root=src, dst_root=dst, options=options)

    # Si hay renombrado activo, resolvemos colisiones ANTES de ejecutar
    if options.rename:
        from collections import defaultdict
        targets = defaultdict(int)
        for e in entries:
            if e.operation in ("rename_in_place","copy","move","hardlink","symlink") and e.keep:
                targets[(e.dest[0].parent, e.dest[0].name)] += 1
        if any(c > 1 for c in targets.values()):
            options.collision_strategy = choose_collision_strategy()
            resolve_rename_collisions(entries, in_place_mode=options.in_place_mode, collision_strategy=options.collision_strategy)

    title = (
        "Operaciones en ORIGEN (in-place)"
        if options.in_place_mode
        else ("Destino por Style" if options.move_style and not options.copy_flat else "Destino plano")
    )
    preview_plan(entries, output_base, title)

    # Dry-run
    if USE_RICH:
        console.rule("[bold]Dry-run[/bold]")
    else:
        print("=== Dry-run ===")
    done, errs = execute(entries, simulate=True, action=options.material_action)
    (console.print(f"[green]Dry-run OK:[/green] {done} ops, {errs} errores") if USE_RICH else print(f"Dry-run: {done} ops, {errs} errores"))

    if not confirm("¿Proceder a ejecutar realmente?"):
        (console.print("[yellow]Cancelado.[/yellow]") if USE_RICH else print("Cancelado."))
        return

    if USE_RICH:
        console.rule("[bold]Backup temporal[/bold]")
    else:
        print("=== Backup temporal ===")
    backup_dir = make_backup(entries, src)
    (console.print(f"Backup: [cyan]{backup_dir}[/cyan]") if USE_RICH else print(f"Backup: {backup_dir}"))

    if USE_RICH:
        console.rule("[bold]Ejecución[/bold]")
    else:
        print("=== Ejecución ===")
    done_real, errs_real = execute(entries, simulate=False, action=options.material_action)

    csv_path = write_csv(entries, output_base)

    if USE_RICH:
        console.rule("[bold]Resumen[/bold]")
        console.print(f"Operaciones: {done_real} | Errores: {errs_real}")
        console.print(f"Estrategia de colisión: [cyan]{options.collision_strategy or 'n/a'}[/cyan]")
        console.print(f"Índice CSV: [cyan]{csv_path}[/cyan]")
    else:
        print("=== Resumen ===")
        print(f"Operaciones: {done_real} | Errores: {errs_real}")
        print(f"Estrategia de colisión: {options.collision_strategy or 'n/a'}")
        print(f"Índice CSV: {csv_path}")

    if errs_real == 0:
        try:
            shutil.rmtree(backup_dir, ignore_errors=True)
            if USE_RICH:
                console.print("[green]Backup temporal eliminado.[/green]")
        except Exception as ex:
            _warn(f"No se pudo eliminar backup temporal: {ex}")
    else:
        _warn("Hubo errores. El backup se conserva para rollback manual si hiciera falta.")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        if USE_RICH: console.print("\n[red]Interrumpido.[/red]")
        else: print("\nInterrumpido.")
        sys.exit(1)
