# -*- mode: python ; coding: utf-8 -*-
import sys
from pathlib import Path

root = Path(SPECPATH).parent


a = Analysis(
    [str(root / 'studio.py')],
    pathex=[str(root)],
    binaries=[],
    datas=[(str(root / 'native/player.c'), 'native'), (str(root / 'AGENTS.md'), '.'), (str(root / 'LICENSE'), '.'),
           *[(str(f), str(f.parent.relative_to(root)))
             for folder in ('crossfire', 'switchback', 'meridian/ray')
             for pattern in ('*.cpp', '*.h', '*.inc')
             for f in (root / 'samples' / folder).glob(pattern)]],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='Dreamer',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='Dreamer',
)
if sys.platform == 'darwin':
    app = BUNDLE(coll, name='Dreamer.app', bundle_identifier='org.dreamer.studio')
