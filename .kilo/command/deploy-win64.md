---
description: Build the Windows x64 release with PyInstaller and package pyModSlave-v<version>-win64.zip
---

# Deploy Windows x64 (win64)

Build and package the Windows x86_64 distributable. Output: the versioned zip in the
`dist` folder. Run every command from the repository root.

## 1. Verify platform

Confirm the host is Windows x86_64 before building:

```powershell
if ($env:PROCESSOR_ARCHITECTURE -ne "AMD64") {
    throw "Expected Windows x86_64 (AMD64), got $env:PROCESSOR_ARCHITECTURE"
}
```

## 2. Build with PyInstaller

Use the project `.venv` and the shipped `pyModSlave.spec` (the spec handles the
Windows branch itself). Run from the repository root:

```powershell
if (-not (Test-Path ".\.venv\Scripts\python.exe")) {
    throw "Missing .venv. Create it with: py -m venv .venv; .\.venv\Scripts\pip install pyinstaller PyQt5 modbus_tk pyserial"
}
& ".\.venv\Scripts\python.exe" -m PyInstaller pyModSlave.spec --noconfirm --clean
if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed" }
```

## 3. Locate the build output

The shipped Windows spec produces a single-file executable at `dist\pyModSlave.exe`.
If the spec is later switched to a `COLLECT` folder layout, the output will instead be
`dist\pyModSlave\`. The packaging step below handles both.

## 4. Create the versioned zip

Read `_VERSION` from `ModSlaveAbout.py` and zip the output into the `dist` folder,
preserving a clean extraction layout:

```powershell
$version = (Select-String -Path ModSlaveAbout.py -Pattern '^_VERSION\s*=\s*"([^"]+)"' | Select-Object -First 1).Matches.Groups[1].Value
if (-not $version) { throw "Could not read _VERSION from ModSlaveAbout.py" }

$zip = Join-Path "dist" "pyModSlave-v${version}-win64.zip"
if (Test-Path -LiteralPath $zip) { Remove-Item -LiteralPath $zip -Force }

if (Test-Path -LiteralPath "dist\pyModSlave") {
    # Single-folder (COLLECT) distribution
    Compress-Archive -Path "dist\pyModSlave" -DestinationPath $zip -Force
} elseif (Test-Path -LiteralPath "dist\pyModSlave.exe") {
    # Single-file executable (current spec on Windows)
    Compress-Archive -Path "dist\pyModSlave.exe" -DestinationPath $zip -Force
} else {
    throw "No build output found under dist\"
}

Write-Output "Created $zip"
```

## 5. Report

Return the created archive path, its size, and the version used.
Ship the entire archive; do not extract only the executable.
