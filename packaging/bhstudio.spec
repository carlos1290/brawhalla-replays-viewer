# -*- mode: python ; coding: utf-8 -*-

from pathlib import Path

block_cipher = None

a = Analysis(
    ["src/bhstudio/cli.py"],
    pathex=["src"],
    binaries=[],
    datas=[("src/bhstudio/data", "bhstudio/data"), ("src/bhstudio/ui/qml", "bhstudio/ui/qml")],
    hiddenimports=["bhstudio.core", "bhstudio.ui", "bhstudio.render", "bhstudio.capture"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="bhstudio",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
)

