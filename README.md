# 🗂️ sortify

A tiny CLI tool that stops your Downloads folder from looking like a crime scene.

`sortify` scans a folder and sorts every file into subfolders by type — Images, Documents, Videos, Audio, Archives, Installers, Code, and Other. No config, no setup, just point it at a folder.

## Why

Everyone's Downloads folder is chaos. This fixes that in one command, safely — with a dry-run mode so you can preview before anything moves, and an undo command in case you change your mind.

## Install

```bash
git clone https://github.com/Yorocc/sortify.git
cd sortify
```

No dependencies — just Python 3.

## Usage

```bash
# Preview what would happen (nothing is moved)
python sortify.py ~/Downloads --dry-run

# Actually organize the folder
python sortify.py ~/Downloads

# Undo the last run
python sortify.py ~/Downloads --undo
```

## Example

```
$ python sortify.py ~/Downloads --dry-run
[DRY RUN] Would move: resume.pdf     -> Documents/resume.pdf
[DRY RUN] Would move: wallpaper.png  -> Images/wallpaper.png
[DRY RUN] Would move: setup.exe      -> Installers/setup.exe
[DRY RUN] Would move: song.mp3       -> Audio/song.mp3

Dry run complete. No files were moved. Remove --dry-run to apply changes.
```

## Features

- 📁 Sorts by file type into clearly named folders
- 🔍 `--dry-run` — preview changes with zero risk
- ↩️ `--undo` — instantly revert the last run
- 🚫 Never overwrites files — automatically renames on conflict
- 🐍 Zero dependencies, pure Python standard library

## Roadmap

- [ ] Custom category rules via a config file
- [ ] Recursive mode for nested folders
- [ ] Scheduled/background auto-organize mode

## License

MIT