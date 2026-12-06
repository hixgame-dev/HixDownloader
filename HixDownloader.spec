# -*- mode: python ; coding: utf-8 -*-

import sys

is_mac = sys.platform == "darwin"
icon = "assets/HixDownloader.icns" if is_mac else ("assets/HixDownloader.ico" if sys.platform == "win32" else None)


a = Analysis(
    ['HixDownloader.py'],
    pathex=[],
    binaries=[],
    datas=[('assets/icon64.png', 'assets')],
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
    name='HixDownloader',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=icon,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='HixDownloader',
)
if is_mac:
    app = BUNDLE(
        coll,
        name='HixDownloader.app',
        icon=icon,
        bundle_identifier='dev.hixgame.HixDownloader',
        version='1.1.0',
    )
