# -*- mode: python ; coding: utf-8 -*-
import sys
from pathlib import Path

root = Path(SPECPATH).parent
sys.path.insert(0, str(root))
from dreamer import cpp

(root / 'build/tracer').mkdir(parents=True, exist_ok=True)
tracer = cpp.build(root / 'build/tracer')


a = Analysis(
    [str(root / 'studio.py')],
    pathex=[str(root)],
    binaries=[(str(tracer), 'tracer')],
    datas=[(str(root / 'native/player.c'), 'native'), (str(root / 'native/tracer.cpp'), 'native'), (str(root / 'AGENTS.md'), '.'), (str(root / 'LICENSE'), '.')],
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
