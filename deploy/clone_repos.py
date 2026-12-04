#!/usr/bin/env python3
"""
Klont alle Repos aus einer repos.txt und wählt pro Repo den passenden Branch.

Stages (Fallback-Kaskade):
  Stage 2: dynamischer Branch (Argument am Skript, z.B. Feature-Branch)
  Stage 1: Testtag-Branch (fix konfigurierbar, Default "Testtag")
  Stage 0: Hauptbranch (fix konfigurierbar, Default "main" bzw. "master")

Ablauf pro Repo:
  - Wird ein Stage-2-Branch übergeben:  Stage 2 -> Stage 1 -> Stage 0
  - Wird KEIN Stage-2-Branch übergeben: Stage 0
    (mit --default-stage 1 stattdessen: Stage 1 -> Stage 0)

Die Branches werden vorab per `git ls-remote --heads` erkannt. Geklont wird
immer vollständig (alle Branches und Tags), ausgecheckt wird der gewählte
Branch. Zusätzlich wird für jeden Remote-Branch ein lokaler Tracking-Branch
angelegt, sodass man auch offline mit `git switch <branch>` wechseln kann.

repos.txt: eine Repo-URL pro Zeile, Leerzeilen und #-Kommentare werden ignoriert.

Beispiele:
  ./clone_repos.py                         # alle Repos auf main/master
  ./clone_repos.py feature/neue-regelung   # Feature -> Testtag -> main/master
  ./clone_repos.py -f meine_repos.txt --path ./ws --stage1 Testtag-2026 feature/x
"""
import argparse
import os
import re
import subprocess
import sys
from pathlib import Path


def remote_branches(url: str) -> set[str]:
    """Liefert alle Branch-Namen des Remote-Repos, ohne zu klonen."""
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}  # nie interaktiv nach Passwort fragen
    res = subprocess.run(
        ["git", "ls-remote", "--heads", url],
        capture_output=True, text=True, env=env,
    )
    if res.returncode != 0:
        raise RuntimeError(res.stderr.strip() or "git ls-remote fehlgeschlagen")
    prefix = "refs/heads/"
    return {
        line.split("\t", 1)[1][len(prefix):]
        for line in res.stdout.splitlines()
        if "\t" in line and line.split("\t", 1)[1].startswith(prefix)
    }


def pick_stage0(branches: set[str], candidates: list[str]) -> str | None:
    found = [c for c in candidates if c in branches]
    if len(found) > 1:
        print(f"    Warnung: mehrere Stage-0-Branches gefunden {found}, nehme '{found[0]}'")
    return found[0] if found else None


def resolve_branch(branches, stage2, stage1, stage0_candidates, default_stage):
    """Gibt (branch, stage) zurück oder (None, None)."""
    # Stage 2 (dynamisch), nur wenn angegeben
    if stage2 and stage2 in branches:
        return stage2, 2
    if stage2:
        print(f"    Stage 2 '{stage2}' nicht vorhanden -> Fallback")

    # Stage 1 (Testtag): bei übergebenem Stage 2 oder bei --default-stage 1
    if (stage2 or default_stage >= 1) and stage1 in branches:
        return stage1, 1
    if stage2 or default_stage >= 1:
        print(f"    Stage 1 '{stage1}' nicht vorhanden -> Fallback")

    # Stage 0 (main/master)
    b0 = pick_stage0(branches, stage0_candidates)
    if b0:
        return b0, 0
    return None, None


def create_local_branches(repo_dir: Path, remote_branches_: set[str]) -> list[str]:
    """Legt für alle Remote-Branches, die lokal fehlen, Tracking-Branches an."""
    res = subprocess.run(
        ["git", "-C", str(repo_dir), "branch", "--format=%(refname:short)"],
        capture_output=True, text=True,
    )
    local = set(res.stdout.split())
    created = []
    for b in sorted(remote_branches_ - local):
        r = subprocess.run(
            ["git", "-C", str(repo_dir), "branch", "--track", b, f"origin/{b}"],
            capture_output=True, text=True,
        )
        if r.returncode == 0:
            created.append(b)
        else:
            print(f"    Warnung: lokaler Branch '{b}' nicht anlegbar: {r.stderr.strip()}")
    return created


def repo_name(url: str) -> str:
    name = re.split(r"[/:]", url.rstrip("/"))[-1]
    return name[:-4] if name.endswith(".git") else name


def read_repos(path: Path) -> list[str]:
    lines = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.split(" #", 1)[0].strip()
        if line and not line.startswith("#"):
            lines.append(line)
    return lines


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("branch", nargs="?", default="",
                   help="Stage 2: dynamischer Branch (leer = Stage 0)")
    p.add_argument("-f", "--file", default="repos.txt", help="Repo-Liste (Default: repos.txt)")
    p.add_argument("-p", "--path", "-d", "--dest", dest="dest", default=".",
                   help="Zielverzeichnis, in das die Repos geklont werden (Default: .)")
    p.add_argument("--stage0", default="main,master",
                   help="Stage 0, kommagetrennte Kandidaten (Default: main,master)")
    p.add_argument("--stage1", default="Testtag", help="Stage 1 Branch (Default: Testtag)")
    p.add_argument("--default-stage", type=int, choices=[0, 1], default=0,
                   help="Start-Stage, wenn kein Stage-2-Branch übergeben wurde (Default: 0)")
    args = p.parse_args()

    repos_file = Path(args.file)
    if not repos_file.is_file():
        print(f"Datei nicht gefunden: {repos_file}", file=sys.stderr)
        return 2

    stage0 = [s.strip() for s in args.stage0.split(",") if s.strip()]
    dest_root = Path(args.dest)
    dest_root.mkdir(parents=True, exist_ok=True)

    results = []  # (name, status, detail)
    for url in read_repos(repos_file):
        name = repo_name(url)
        target = dest_root / name
        print(f"[{name}] {url}")

        if target.exists():
            print("    übersprungen: Zielordner existiert bereits")
            results.append((name, "SKIP", "existiert bereits"))
            continue

        try:
            branches = remote_branches(url)
            branch, stage = resolve_branch(
                branches, args.branch, args.stage1, stage0, args.default_stage
            )
            if branch is None:
                raise RuntimeError(f"kein passender Branch (vorhanden: {sorted(branches) or 'keine'})")

            # Vollständiger Clone: alle Branches und Tags werden geholt,
            # ausgecheckt wird nur der gewählte Branch.
            res = subprocess.run(
                ["git", "clone", "--branch", branch, url, str(target)],
                capture_output=True, text=True,
                env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
            )
            if res.returncode != 0:
                raise RuntimeError(res.stderr.strip())

            # Für jeden Remote-Branch einen lokalen Tracking-Branch anlegen,
            # damit man auch offline einfach mit `git switch <branch>` wechseln kann.
            created = create_local_branches(target, branches)
            print(f"    {len(created)} weitere lokale Branches angelegt")

            print(f"    OK: Stage {stage} -> '{branch}'")
            results.append((name, "OK", f"Stage {stage}: {branch}"))
        except Exception as e:
            print(f"    FEHLER: {e}")
            results.append((name, "FAIL", str(e).splitlines()[0] if str(e) else "unbekannt"))

    print("\n=== Zusammenfassung ===")
    for name, status, detail in results:
        print(f"{status:5} {name:30} {detail}")
    return 1 if any(s == "FAIL" for _, s, _ in results) else 0


if __name__ == "__main__":
    sys.exit(main())
