#!/usr/bin/env python3
"""Organize a folder's files into type-based subfolders.

Dependency-free CLI that groups files into Images, Documents, Videos, Audio,
Archives, Installers, Code, and Other. Supports --dry-run previews and --undo.

Usage:
    python sortify.py <folder> [--dry-run]
    python sortify.py <folder> --undo
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

HISTORY_FILE = ".sortify_history.json"
DEFAULT_CATEGORY = "Other"

CATEGORY_EXTENSIONS: dict[str, set[str]] = {
    "Images": {
        ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp", ".ico",
        ".tif", ".tiff", ".heic", ".heif", ".raw", ".avif", ".psd",
    },
    "Documents": {
        ".pdf", ".doc", ".docx", ".txt", ".md", ".rtf", ".odt", ".pages",
        ".xls", ".xlsx", ".csv", ".ppt", ".pptx", ".odp", ".epub", ".tex",
    },
    "Videos": {
        ".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm", ".m4v",
        ".mpeg", ".mpg", ".ogv", ".ts",
    },
    "Audio": {
        ".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a", ".wma", ".opus",
        ".aiff", ".mid", ".midi",
    },
    "Archives": {
        ".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz", ".tgz",
        ".tbz2", ".iso", ".tar.gz", ".tar.bz2",
    },
    "Installers": {
        ".exe", ".msi", ".dmg", ".pkg", ".deb", ".apk", ".app", ".crdownload",
    },
    "Code": {
        ".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".c", ".cpp", ".cc",
        ".h", ".hpp", ".html", ".htm", ".css", ".scss", ".json", ".xml",
        ".yaml", ".yml", ".toml", ".ini", ".cfg", ".rb", ".go", ".rs",
        ".php", ".sql", ".sh", ".ps1", ".kt", ".swift", ".lua", ".dart", ".cs",
    },
}


def categorize(path: Path) -> str:
    """Map a file to its category based on its extension."""
    extension = path.suffix.lower()
    for category, extensions in CATEGORY_EXTENSIONS.items():
        if extension in extensions:
            return category
    return DEFAULT_CATEGORY


def unique_path(path: Path) -> Path:
    """Return a free path, appending ' (n)' to the filename on conflict."""
    if not path.exists():
        return path
    stem, suffix = path.stem, path.suffix
    for index in range(1, 10001):
        candidate = path.with_name(f"{stem} ({index}){suffix}")
        if not candidate.exists():
            return candidate
    raise RuntimeError(f"Could not find a free name for {path}")


def read_history(history_file: Path) -> list[list[str]]:
    """Load recorded runs from disk, returning an empty list when unavailable."""
    if not history_file.exists():
        return []
    try:
        data = json.loads(history_file.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return data
    except (ValueError, OSError):
        pass
    return []


def write_history(history_file: Path, runs: list[list[str]]) -> None:
    """Persist recorded runs, removing the file when the history is empty."""
    if runs:
        history_file.write_text(
            json.dumps(runs, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        return
    try:
        history_file.unlink()
    except OSError:
        pass


def pending_files(folder: Path) -> list[Path]:
    """Return top-level, non-hidden files eligible for sorting."""
    return [
        path
        for path in folder.iterdir()
        if path.is_file()
        and not path.name.startswith(".")
        and path.name != HISTORY_FILE
    ]


def organize(folder: Path, dry_run: bool, verbose: bool) -> tuple[int, list[list[str]]]:
    """Move top-level files into category subfolders, returning the operation log."""
    if dry_run:
        planned = 0
        for source in pending_files(folder):
            category = categorize(source)
            if verbose:
                print(f"[DRY RUN] Would move: {source.name:<24} -> {category}/{source.name}")
            planned += 1
        return planned, []

    history_file = folder / HISTORY_FILE
    runs = read_history(history_file)
    current_run: list[list[str]] = []
    moved = 0

    for source in pending_files(folder):
        category = categorize(source)
        target_folder = folder / category
        target_folder.mkdir(exist_ok=True)
        target = unique_path(target_folder / source.name)
        shutil.move(str(source), str(target))

        current_run.append([str(source), str(target)])
        if verbose:
            print(f"[MOVED] {source.name:<24} -> {category}/{target.name}")
        moved += 1

    if current_run:
        runs.append(current_run)
        write_history(history_file, runs)

    return moved, current_run


def undo(folder: Path, verbose: bool) -> int:
    """Revert the most recent recorded sort run."""
    history_file = folder / HISTORY_FILE
    runs = read_history(history_file)

    if not runs:
        print("Nothing to undo - no recorded sort runs for this folder.")
        return 0

    last_run = runs.pop()
    restored = 0
    for source_str, target_str in reversed(last_run):
        source, target = Path(source_str), Path(target_str)
        if target.exists():
            destination = unique_path(source)
            shutil.move(str(target), str(destination))
            if verbose:
                print(f"[UNDO] {target.name} -> {destination}")
            restored += 1
        elif verbose:
            print(f"[SKIP] {target_str} not found - nothing to restore.")

    write_history(history_file, runs)
    print(f"Undo complete. Restored {restored} file(s).")
    return restored


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sortify",
        description="Organize a folder's files into subfolders by type.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python sortify.py ~/Downloads --dry-run\n"
            "  python sortify.py ~/Downloads\n"
            "  python sortify.py ~/Downloads --undo"
        ),
    )
    parser.add_argument("folder", help="The folder whose files should be sorted.")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview which files would move without moving anything.",
    )
    parser.add_argument(
        "--undo",
        action="store_true",
        help="Revert the last sort run for this folder.",
    )
    parser.add_argument(
        "-q",
        "--quiet",
        action="store_true",
        help="Only print the final summary / errors.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    verbose = not args.quiet

    folder = Path(args.folder).expanduser().resolve()
    if not folder.is_dir():
        print(f"error: '{args.folder}' is not a directory", file=sys.stderr)
        return 1

    if args.undo:
        undo(folder, verbose)
        return 0

    moved, _ = organize(folder, args.dry_run, verbose)
    if args.dry_run:
        print("Dry run complete. No files were moved. Remove --dry-run to apply changes.")
    else:
        print(f"Done. Moved {moved} file(s) into category folders.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())