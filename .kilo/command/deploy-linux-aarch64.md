---
description: Build the Linux aarch64 release with PyInstaller and package pyModSlave-v<version>-aarch64.zip
---

# Deploy Linux aarch64

Build and package the Linux aarch64 (arm64) distributable. Output: the versioned zip
in the `dist` folder. Run every command from the repository root.

PyInstaller cannot cross-compile architectures. The build must execute on a native
aarch64 host.

## 1. Verify platform

Confirm the host is Linux aarch64 before building:

```bash
set -euo pipefail
[ "$(uname -s)" = "Linux" ] || { echo "Expected Linux host"; exit 1; }
[ "$(uname -m)" = "aarch64" ] || { echo "Expected aarch64, got $(uname -m)"; exit 1; }
```

## 2. Build with PyInstaller

Use the project `.venv` and the shipped `pyModSlave.spec` (the spec's non-Windows
branch emits a `COLLECT` folder). Create the venv with the required runtime
dependencies if it is missing:

```bash
set -euo pipefail
if [ ! -x .venv/bin/python ]; then
    python3 -m venv .venv
    ./.venv/bin/pip install --upgrade pip
    ./.venv/bin/pip install pyinstaller PyQt5 modbus_tk pyserial
fi

./.venv/bin/python -m PyInstaller pyModSlave.spec --noconfirm --clean
```

## 3. Locate the build output

The non-Windows branch produces a folder distribution at `dist/pyModSlave/` containing
the `pyModSlave` executable plus its bundled PyQt5 dependencies. Ship the whole folder.

## 4. Create the versioned zip

Read `_VERSION` from `ModSlaveAbout.py` and package the `pyModSlave/` folder with its
top-level directory preserved, writing the archive to the `dist` folder:

```bash
set -euo pipefail
VERSION=$(grep -oP '^_VERSION\s*=\s*"\K[^"]+' ModSlaveAbout.py | head -n 1)
[ -n "$VERSION" ] || { echo "Could not read _VERSION from ModSlaveAbout.py"; exit 1; }

[ -d dist/pyModSlave ] || { echo "Missing dist/pyModSlave build output"; exit 1; }

ZIP_NAME="pyModSlave-v${VERSION}-aarch64.zip"
ZIP="dist/${ZIP_NAME}"
rm -f "$ZIP"
(cd dist && zip -r "${ZIP_NAME}" pyModSlave/)
echo "Created ${ZIP}"
```

If `zip` is unavailable, install it (`sudo apt-get install -y zip`) or create the
archive with Python:

```bash
./.venv/bin/python - "$ZIP" <<'PY'
import sys, zipfile, os
out = sys.argv[1]
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
    for root, _, files in os.walk("dist/pyModSlave"):
        for name in files:
            full = os.path.join(root, name)
            zf.write(full, os.path.join("pyModSlave", os.path.relpath(full, "dist/pyModSlave")))
print("Created", out)
PY
```

## 5. Verify the artifact is aarch64

Confirm the packaged executable is an aarch64 ELF binary:

```bash
file dist/pyModSlave/pyModSlave
```

The output must mention `ARM aarch64` (or `AArch64`). If it reports `x86-64`, the
wrong build host was used.

## 6. Report

Return the created archive path, its size, the version used, and the `file` output
confirming aarch64. Ship the whole `dist/pyModSlave/` folder inside the archive.
