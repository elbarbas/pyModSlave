# -*- mode: python ; coding: utf-8 -*-
import sys
import os

block_cipher = None

# Get the directory containing this spec file
spec_dir = os.path.dirname(os.path.abspath(sys.argv[0])) if '__file__' not in globals() else os.path.dirname(os.path.abspath(__file__))

a = Analysis(['pyModSlave.py'],
             pathex=[spec_dir],
             binaries=[],
             datas=[('ManModbus/*', 'ManModbus'),
                    ('ManModbus/images/*', 'ManModbus/images'),
                    ('ManModbus/js/*', 'ManModbus/js'),
                    ('ManModbus/style/*', 'ManModbus/style')],
             hiddenimports=['serial.tools.list_ports', 'serial.tools.list_ports_posix', 'serial.tools.list_ports_windows'],
             hookspath=[],
             runtime_hooks=[],
             excludes=[],
             win_no_prefer_redirects=False,
             win_private_assemblies=False,
             cipher=block_cipher,
             noarchive=False)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

# Platform-specific EXE options
if sys.platform == 'win32':
    # Windows: single executable with icon
    exe = EXE(pyz,
              a.scripts,
              a.binaries,
              a.zipfiles,
              a.datas,
              [],
              name='pyModSlave',
              debug=False,
              bootloader_ignore_signals=False,
              strip=False,
              upx=True,
              console=False,
              icon='ui/icons/Bus.ico' if os.path.exists('ui/icons/Bus.ico') else None)
else:
    # Linux/macOS: folder with dependencies (COLLECT)
    exe = EXE(pyz,
              a.scripts,
              [],
              exclude_binaries=True,
              name='pyModSlave',
              debug=False,
              bootloader_ignore_signals=False,
              strip=False,
              upx=True,
              console=False)

if sys.platform == 'win32':
    # Windows: already a single exe, no COLLECT needed
    pass
else:
    # Linux/macOS: create distribution folder
    coll = COLLECT(exe,
                   a.binaries,
                   a.zipfiles,
                   a.datas,
                   strip=False,
                   upx=True,
                   upx_exclude=[],
                   name='pyModSlave')