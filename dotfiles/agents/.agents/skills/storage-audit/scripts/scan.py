#!/usr/bin/env python3
import json
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

GIGABYTE = 1_000_000_000
DRILL_THRESHOLD_BYTES = 3 * GIGABYTE
LIST_THRESHOLD_BYTES = 1 * GIGABYTE
MAX_DRILL_DEPTH = 4
MAX_WORKERS = 4
MOLE_TIMEOUT_SECONDS = 600
DATA_VOLUME = "/System/Volumes/Data"
HOME = Path.home()
SKIP_DRILL_NAMES = {"node_modules", ".git", ".pnpm-store", ".next", "Pods"}
WORKTREE_PARENT_MARKERS = (".worktrees", "/.claude/worktrees", "/.t3/worktrees")


@dataclass
class Entry:
    path: str
    size: int
    depth: int
    is_dir: bool
    is_insight: bool = False
    children: list["Entry"] = field(default_factory=list)


def run_mole_analyze(path: str | None) -> dict:
    command = ["mo", "analyze", "--json"]
    if path:
        command.append(path)
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        timeout=MOLE_TIMEOUT_SECONDS,
    )
    if result.returncode != 0 or not result.stdout.strip():
        return {"entries": [], "scan_status": "failed"}
    return json.loads(result.stdout)


def format_size(size: int) -> str:
    return f"{size / GIGABYTE:7.1f} GB"


def shorten(path: str) -> str:
    home = str(HOME)
    if path.startswith(home):
        return "~" + path[len(home):]
    return path


def should_drill(entry: Entry) -> bool:
    is_big_enough = entry.size >= DRILL_THRESHOLD_BYTES
    is_skipped = Path(entry.path).name in SKIP_DRILL_NAMES
    return entry.is_dir and is_big_enough and not is_skipped and entry.depth < MAX_DRILL_DEPTH


def is_worktree_parent(path: str) -> bool:
    return any(path.endswith(marker) for marker in WORKTREE_PARENT_MARKERS)


def to_entries(raw: dict, depth: int) -> list[Entry]:
    entries = [
        Entry(
            path=item["path"],
            size=item["size"],
            depth=depth,
            is_dir=item.get("is_dir", False),
            is_insight=item.get("insight", False),
        )
        for item in raw.get("entries", [])
    ]
    return sorted(entries, key=lambda entry: -entry.size)


def drill(entries: list[Entry], executor: ThreadPoolExecutor) -> None:
    to_scan = [entry for entry in entries if should_drill(entry) and not is_worktree_parent(entry.path)]
    results = executor.map(lambda entry: run_mole_analyze(entry.path), to_scan)
    for entry, raw in zip(to_scan, results):
        entry.children = [child for child in to_entries(raw, entry.depth + 1) if child.size >= LIST_THRESHOLD_BYTES]
        drill(entry.children, executor)


def print_tree(entries: list[Entry]) -> None:
    for entry in entries:
        if entry.size < LIST_THRESHOLD_BYTES:
            continue
        indent = "  " * entry.depth
        print(f"{format_size(entry.size)}  {indent}{shorten(entry.path)}")
        print_tree(entry.children)


def print_disk_summary() -> None:
    usage = shutil.disk_usage(DATA_VOLUME)
    print("## Disk")
    print(f"total {format_size(usage.total)} | used {format_size(usage.used)} | free {format_size(usage.free)}")


def print_overview(overview: dict) -> None:
    print("\n## Mole overview (machine-wide, includes mole insights)")
    for entry in to_entries(overview, 0):
        insight = "  [insight]" if entry.is_insight else ""
        print(f"{format_size(entry.size)}  {shorten(entry.path)}{insight}")


def git_dirty_count(worktree: Path) -> int | None:
    result = subprocess.run(
        ["git", "-C", str(worktree), "status", "--porcelain"],
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        timeout=60,
    )
    if result.returncode != 0:
        return None
    return len([line for line in result.stdout.splitlines() if line.strip()])


def days_since_modified(path: Path) -> int:
    return int((time.time() - path.stat().st_mtime) // 86400)


def find_worktree_parents(entries: list[Entry]) -> list[Entry]:
    found = []
    for entry in entries:
        if is_worktree_parent(entry.path):
            found.append(entry)
            continue
        found.extend(find_worktree_parents(entry.children))
    return found


def is_git_checkout(path: str) -> bool:
    return (Path(path) / ".git").exists()


def list_worktrees(parent_path: str) -> list[Entry]:
    worktrees = []
    for child in to_entries(run_mole_analyze(parent_path), 0):
        if not child.is_dir:
            continue
        if is_git_checkout(child.path):
            worktrees.append(child)
            continue
        worktrees.extend(entry for entry in to_entries(run_mole_analyze(child.path), 0) if is_git_checkout(entry.path))
    return sorted(worktrees, key=lambda entry: -entry.size)


def print_worktree_parent(parent: Entry) -> None:
    worktrees = list_worktrees(parent.path)
    print(f"\n### {shorten(parent.path)}: {len(worktrees)} worktrees, {format_size(parent.size).strip()}")
    print("   size     age  dirty  path")
    for worktree in worktrees:
        worktree_path = Path(worktree.path)
        dirty = git_dirty_count(worktree_path)
        dirty_label = "n/a" if dirty is None else str(dirty)
        age = days_since_modified(worktree_path)
        print(f"{format_size(worktree.size)} {age:4d}d {dirty_label:>6}  {shorten(worktree.path)}")


def print_worktrees(entries: list[Entry]) -> None:
    parents = find_worktree_parents(entries)
    if not parents:
        return
    print("\n## Git worktree folders (age = days since folder change, dirty = uncommitted files)")
    for parent in parents:
        print_worktree_parent(parent)


def main() -> int:
    if not shutil.which("mo"):
        print("mole CLI (mo) is not installed: brew install mole", file=sys.stderr)
        return 1
    print_disk_summary()
    overview = run_mole_analyze(None)
    print_overview(overview)
    home_entries = to_entries(run_mole_analyze(str(HOME)), 0)
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        drill(home_entries, executor)
    print(f"\n## Home tree (folders >= {LIST_THRESHOLD_BYTES // GIGABYTE} GB, drilled into folders >= {DRILL_THRESHOLD_BYTES // GIGABYTE} GB)")
    print_tree(home_entries)
    print_worktrees(home_entries)
    return 0


if __name__ == "__main__":
    sys.exit(main())
