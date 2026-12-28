---
name: py-deploy
description: Build the PyQt5 application with PyInstaller for Windows, Linux x86_64, and Linux aarch64. Detects an existing .spec file and uses it; if none exists, generates one from the bundled template.
---

# PyInstaller Build Skill

## When to Use This Skill

- User asks to build, package, compile, freeze, or distribute the app.
- User asks to create or review a PyInstaller spec file.
- User types `/py-deploy`.

## Supported Platforms

| Platform | Build method | Output | Notes |
|----------|-------------|--------|-------|
| Windows (x86_64) | Native PyInstaller on Windows | `dist/pyModSlave/pyModSlave.exe` | Single-folder; icon = .ico |
| Linux x86_64 | Native PyInstaller on Linux | `dist/pyModSlave/pyModSlave` | Folder distribution |
| Linux aarch64 | Native on aarch64 host, or Docker `--platform linux/arm64`, or QEMU | `dist/pyModSlave/pyModSlave` | Cannot cross-compile arch from x86_64 |

## Steps

### 1. Detect Platform and Architecture

Run the appropriate command for the host OS:

- Linux/macOS: `uname -s` (OS) and `uname -m` (architecture)
  - `Linux` + `x86_64` → Linux x86_64
  - `Linux` + `aarch64` (or `arm64`) → Linux aarch64
- Windows: `ver` (confirms Windows); architecture is typically x86_64

Record `PLATFORM` and `ARCH` for later steps.

### 2. Activate Virtual Environment

Activate the Python virtual environment in `./.venv`:

- Linux/macOS: `source ./.venv/bin/activate`
- Windows: `./.venv/Scripts/activate`

For Linux aarch64 builds, the virtual environment must itself be an aarch64 environment (created on an aarch64 host or inside an aarch64 container).

### 3. Detect Spec File

Search the project root (and one level deep) for `*.spec`.

- **If found** → use it directly; go to step 5.
- **If not found** → generate one from the template below (step 4).

The project already ships `pyModSlave.spec`, which handles Windows vs Linux via `sys.platform` checks.

### 4. Generate Spec from Template (if missing)

Determine:
- `APP_NAME` — from `pyproject.toml` (`[project] name`) or `setup.py`; for this project, `pyModSlave` (from `pypi/setup.py`).
- `ENTRY_SCRIPT` — the main Python file; for this project, `pyModSlave.py`.
- `ICON` — Windows: `ui/icons/Bus.ico`; Linux: a PNG under `ui/icons/`.

Create `pyModSlave.spec`:

```python
# -*- mode: python ; coding: utf-8 -*-
import sys
import os

block_cipher = None

# --- Configuration ---
APP_NAME = "pyModSlave"
ENTRY_SCRIPT = "pyModSlave.py"
ICON = "ui/icons/Bus.ico" if sys.platform == "win32" else "ui/icons/bullet-green-16.png"

spec_dir = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()

a = Analysis(
    [ENTRY_SCRIPT],
    pathex=[spec_dir],
    binaries=[],
    datas=[
        ("ManModbus/*", "ManModbus"),
        ("ManModbus/images/*", "ManModbus/images"),
        ("ManModbus/js/*", "ManModbus/js"),
        ("ManModbus/style/*", "ManModbus/style"),
        ("ui/icons/*", "ui/icons"),
    ],
    hiddenimports=[
        "PyQt5.QtCore",
        "PyQt5.QtGui",
        "PyQt5.QtWidgets",
        "modbus_tk",
        "ModFactory",
        "Utils",
        "serial",
    ],
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

# Platform-specific EXE options
if sys.platform == "win32":
    # Windows: single-folder executable with icon
    exe = EXE(
        pyz,
        a.scripts,
        a.binaries,
        a.zipfiles,
        a.datas,
        [],
        name=APP_NAME,
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=True,
        console=False,
        icon=ICON if os.path.exists(ICON) else None,
    )
else:
    # Linux (x86_64 and aarch64): folder with dependencies (COLLECT)
    exe = EXE(
        pyz,
        a.scripts,
        [],
        exclude_binaries=True,
        name=APP_NAME,
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=True,
        console=False,
    )

if sys.platform == "win32":
    # Windows: already a single-folder exe, no COLLECT needed
    pass
else:
    # Linux: create distribution folder
    coll = COLLECT(
        exe,
        a.binaries,
        a.zipfiles,
        a.datas,
        strip=False,
        upx=True,
        upx_exclude=[],
        name=APP_NAME,
    )
```

### 5. Build with PyInstaller

Run PyInstaller with the detected spec. Use `--noconfirm` to overwrite prior output and `--clean` to clear the cache.

- **Windows**: `pyinstaller pyModSlave.spec --noconfirm --clean`
- **Linux x86_64**: `pyinstaller pyModSlave.spec --noconfirm --clean`
- **Linux aarch64**: must execute on an aarch64 host:
  - Native aarch64 machine: `pyinstaller pyModSlave.spec --noconfirm --clean`
  - Docker cross-build:
    ```bash
    docker run --rm -it --platform linux/arm64 \
      -v "$(pwd):/app" -w /app \
      python:3.11-slim \
      bash -c "pip install pyinstaller pyqt5 && pyinstaller pyModSlave.spec --noconfirm --clean"
    ```
  - QEMU emulation (slow): install `qemu-user-static` and run the aarch64 Python/PyInstaller under emulation.

> **Important:** PyInstaller cannot produce an aarch64 binary from an x86_64 host (or vice versa) natively. The build must run on the target architecture (native hardware, Docker with `--platform linux/arm64`, or QEMU emulation).

### 6. Locate Output Artifacts

After a successful build, find the distributable under `dist/`:

- Windows: `dist/pyModSlave/pyModSlave.exe` (plus DLLs and resources in the same folder)
- Linux x86_64: `dist/pyModSlave/pyModSlave` (executable) + supporting files
- Linux aarch64: `dist/pyModSlave/pyModSlave` (aarch64 ELF executable) + supporting files

Ship the entire `dist/pyModSlave/` directory (not just the executable), since PyQt5 and its dependencies are bundled alongside it.

### 7. Create Release Zip Archive

Read the version from `ModSlaveAbout.py`:

```bash
VERSION=$(grep -oP '^_VERSION\s*=\s*"\K[^"]+' ModSlaveAbout.py)
```

Pick the archive name from the platform detected in step 1:

| Platform | Zip filename |
|----------|--------------|
| Linux x86_64 | `pyModSlave-v${VERSION}-x86_64.zip` |
| Linux aarch64 | `pyModSlave-v${VERSION}-aarch64.zip` |
| Windows x86_64 | `pyModSlave-v${VERSION}-win64.zip` |

Package the whole `dist/pyModSlave/` folder (not just the executable), preserving the top-level directory so the archive extracts cleanly.

**Linux / macOS** (requires `zip`):

```bash
TAG="x86_64"          # or "aarch64" on an aarch64 host
cd dist && zip -r "pyModSlave-v${VERSION}-${TAG}.zip" pyModSlave/
```

**Windows** (PowerShell):

```powershell
$version = (Select-String -Path ModSlaveAbout.py -Pattern '^_VERSION\s*=\s*"([^"]+)"').Matches.Groups[1].Value
Compress-Archive -Path "dist\pyModSlave" -DestinationPath "pyModSlave-v${VERSION}-win64.zip"
```

The resulting `pyModSlave-v${VERSION}-${TAG}.zip` is the distributable to ship.
