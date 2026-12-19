---
name: pyinstaller
description: Build the PyQt5 application with PyInstaller for Linux or Windows. Detects an existing .spec file and uses it; if none exists, generates one from the bundled template.
---

# PyInstaller Build Skill

## When to Use This Skill

- User asks to build, package, compile, freeze, or distribute the app.
- User asks to create or review a PyInstaller spec file.
- User types `/pyinstaller`.

## Steps

### 1. Detect Platform

Run `uname` (Linux/macOS) or `ver` (Windows) to confirm the OS.

### 2. Activate Virtual Environment

Search the parent directory for a modslave-env virtual environment and activate it:

Linux/macOS: source ../modslave-env/bin/activate
Windows: ../modslave-env/Scripts/activate

### 3. Detect Spec File

Search the project root (and one level deep) for `*.spec`.

- **If found** → use it directly; go to step 5.
- **If not found** → generate one from the template below (step 4).

### 4. Generate Spec from Template

Determine:
- `APP_NAME` — from `pyproject.toml` (`[project] name`) or `setup.py`; if absent, ask.
- `ENTRY_SCRIPT` — the main Python file (e.g. `main.py`); if absent, ask.
- `ICON` — look for `assets/icon.ico` (Windows) or `assets/icon.png` (Linux).

Create `app.spec`:

```python
# -*- mode: python ; coding: utf-8 -*-
import sys
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

# --- Configuration ---
APP_NAME = "MyApp"
ENTRY_SCRIPT = "main.py"
ICON = "assets/icon.ico" if sys.platform == "win32" else "assets/icon.png"

# Collect all PyQt5 data files and submodules
pyqt5_datas = collect_data_files('PyQt5')
pyqt5_hidden = collect_submodules('PyQt5')

a = Analysis(
    [ENTRY_SCRIPT],
    pathex=[],
    binaries=[],
    datas=pyqt5_datas + [('assets', 'assets')],
    hiddenimports=pyqt5_hidden,
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name=APP_NAME,
    debug=False,
    strip=False,
    upx=False,
    console=False,
    icon=ICON,
)   