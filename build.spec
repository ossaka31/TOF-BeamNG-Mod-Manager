# -*- mode: python ; coding: utf-8 -*-
# TOF BeamNG Mod Manager — PyInstaller Build Spec (one-dir for installer)

import os

block_cipher = None

a = Analysis(
    ['src/main.py'],
    pathex=['src'],
    binaries=[],
    datas=[
        ('src/index.html', '.'),
        ('src/favicon.ico', '.'),
        ('src/wallpaper.png', '.'),
    ],
    hiddenimports=[
        'webview',
        'webview.platforms.edgechromium',
        'bottle',
        'groq',
        'google.genai',
        'google.genai.types',
        'proxy_tools',
        'clr_loader',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'customtkinter',
        'tkinter',
        'PIL',
        'matplotlib',
        'numpy',
        'scipy',
        'pandas',
        'pytest',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='TOF BeamNG Mod Manager',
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
    icon='src/favicon.ico',
    version='version_info.py',
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='TOF BeamNG Mod Manager',
)
