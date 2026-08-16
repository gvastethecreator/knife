#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse
import concurrent.futures as cf
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from typing import Dict, List, Optional, Tuple

API_BASE = "https://api.github.com"

def log(msg: str) -> None:
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}] {msg}", flush=True)

def gh_get(url: str, token: Optional[str]) -> Tuple[Optional[List[Dict]], Dict[str, str]]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "org-repo-cloner/1.0"
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            hdrs = {k: v for k, v in resp.headers.items()}
            return data, hdrs
    except urllib.error.HTTPError as e:
        if e.code == 403:
            # Rate limit? Miramos cabeceras
            reset = e.headers.get("X-RateLimit-Reset")
            remaining = e.headers.get("X-RateLimit-Remaining")
            if remaining == "0" and reset:
                try:
                    reset_ts = int(reset)
                    wait_s = max(0, reset_ts - int(time.time()) + 2)
                    log(f"Rate limit reached. Waiting {wait_s}s for reset…")
                    time.sleep(wait_s)
                    return gh_get(url, token)
                except Exception:
                    pass
        raise

def list_org_repos(org: str, include_private: bool, token: Optional[str]) -> List[Dict]:
    """
    Devuelve la lista de repos de una organización (máximo miles, con paginación).
    `include_private` sólo aplica si el token tiene permisos y la cuenta tiene acceso.
    """
    repos: List[Dict] = []
    page = 1
    per_page = 100

    # Para orgs, el endpoint es /orgs/{org}/repos
    visibility = "all" if include_private else "public"

    while True:
        qs = urllib.parse.urlencode({
            "per_page": per_page,
            "page": page,
            "type": "all",         # all: owner, member, public (depende del acceso)
            "sort": "pushed",
            "direction": "desc",
            "visibility": visibility
        })
        url = f"{API_BASE}/orgs/{org}/repos?{qs}"
        data, _ = gh_get(url, token)
        if not data:
            break
        repos.extend(data)
        if len(data) < per_page:
            break
        page += 1
    return repos

def build_clone_target(repo: Dict, protocol: str) -> Tuple[str, str]:
    """
    Devuelve (url_clone, dir_name) según protocolo.
    """
    if protocol == "ssh":
        url = repo.get("ssh_url")
    else:
        url = repo.get("clone_url")  # https
    name = repo.get("name") or "repo"
    return url, name

def run_git_clone(url: str, dest_dir: str, name: str, depth: Optional[int], mirror: bool, retries: int) -> Tuple[str, bool, str]:
    """
    Ejecuta git clone con reintentos. Devuelve (name, success, msg).
    """
    target_path = os.path.join(dest_dir, name if not mirror else f"{name}.git")

    # Skip si ya existe
    if os.path.exists(target_path):
        return name, True, "skip (already exists)"

    clone_cmd = ["git", "clone"]
    if mirror:
        clone_cmd.append("--mirror")
    elif depth and depth > 0:
        clone_cmd += ["--depth", str(depth)]
    clone_cmd += [url, target_path]

    attempt = 0
    while attempt <= retries:
        try:
            subprocess.check_call(clone_cmd, shell=False)
            return name, True, "ok"
        except subprocess.CalledProcessError as e:
            attempt += 1
            if attempt > retries:
                return name, False, f"error (exit {e.returncode})"
            backoff = 2 * attempt
            time.sleep(backoff)

def main():
    parser = argparse.ArgumentParser(
        description="Batch-clone every repository from a GitHub organization or user."
    )
    parser.add_argument("--org", required=True, help="Organization or user name, for example codrops")
    parser.add_argument("--dest", default="repos", help="Destination folder; default: ./repos")
    parser.add_argument("--protocol", choices=["https", "ssh"], default="https", help="Protocol for git clone")
    parser.add_argument("--depth", type=int, default=1, help="Shallow-clone depth; use 0 for full history")
    parser.add_argument("--mirror", action="store_true", help="Clone with --mirror for a bare backup or migration")
    parser.add_argument("--workers", type=int, default=6, help="Number of concurrent clone workers")
    parser.add_argument("--include-forks", action="store_true", help="Include forks; excluded by default")
    parser.add_argument("--include-archived", action="store_true", help="Include archived repositories; excluded by default")
    parser.add_argument("--include-private", action="store_true", help="Include private repositories; requires a token and access")
    parser.add_argument("--token", default=os.environ.get("GITHUB_TOKEN", ""), help="GitHub token for a higher rate limit and private access")
    parser.add_argument("--retries", type=int, default=2, help="Retries per repository")
    args = parser.parse_args()

    # Normaliza depth
    depth = None if args.mirror or args.depth <= 0 else args.depth

    token = args.token.strip() or None

    os.makedirs(args.dest, exist_ok=True)
    log(f"Listing repositories for '{args.org}' (private={args.include_private}, protocol={args.protocol})…")

    try:
        repos = list_org_repos(args.org, include_private=args.include_private, token=token)
    except urllib.error.HTTPError as e:
        log(f"HTTP error while listing repositories: {e.code} {e.reason}")
        sys.exit(1)
    except Exception as e:
        log(f"Error while listing repositories: {e}")
        sys.exit(1)

    if not repos:
        log("No repositories were found, or access was denied.")
        sys.exit(0)

    # Filtros por defecto: sin forks, sin archivados (a menos que el usuario pida incluirlos)
    filtered = []
    for r in repos:
        if not args.include_forks and r.get("fork"):
            continue
        if not args.include_archived and r.get("archived"):
            continue
        filtered.append(r)

    log(f"Total repositories: {len(repos)} | after filters: {len(filtered)}")

    tasks = []
    with cf.ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
        for repo in filtered:
            url, name = build_clone_target(repo, protocol=args.protocol)
            tasks.append(
                ex.submit(
                    run_git_clone,
                    url=url,
                    dest_dir=args.dest,
                    name=name,
                    depth=depth,
                    mirror=args.mirror,
                    retries=args.retries
                )
            )

        ok = 0
        fail = 0
        skipped = 0
        for fut in cf.as_completed(tasks):
            name, success, msg = fut.result()
            if success and msg.startswith("skip"):
                skipped += 1
                log(f"[SKIP] {name} — {msg}")
            elif success:
                ok += 1
                log(f"[OK]   {name} — {msg}")
            else:
                fail += 1
                log(f"[FAIL] {name} — {msg}")

    log(f"Clone run finished. OK={ok}, FAIL={fail}, SKIP={skipped}")

if __name__ == "__main__":
    main()
