# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller specification file for PRIME OS (macOS .app bundle)."""

from pathlib import Path

block_cipher = None
project_root = Path.cwd().resolve()

datas = [
    (str(project_root / 'ui' / 'themes' / '*.qss'), 'ui/themes'),
    (str(project_root / 'resources' / 'icons' / '*'), 'resources/icons'),
    (str(project_root / 'resources' / 'fonts' / '*.ttf'), 'resources/fonts'),
]

hiddenimports = [
    'PySide6.QtCore',
    'PySide6.QtGui',
    'PySide6.QtWidgets',
    'PySide6.QtSvg',
    'pyqtgraph',
    'pyqtgraph.graphicsItems',
    'pyqtgraph.widgets',
]

excludes = [
    'tkinter',
    'matplotlib',
    'scipy',
    'pandas',
    'IPython',
    'jupyter',
    'tornado',
    'zmq',
]

a = Analysis(
    ['app/main.py'],
    pathex=[str(project_root)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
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
    name='PRIME OS',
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
    icon=str(project_root / 'resources' / 'icons' / 'prime_os.icns'),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='PRIME OS',
)

app = BUNDLE(
    coll,
    name='PRIME OS.app',
    icon=str(project_root / 'resources' / 'icons' / 'prime_os.icns'),
    bundle_identifier='com.prime.os.simulator',
    info_plist={
        'CFBundleName': 'PRIME OS',
        'CFBundleDisplayName': 'PRIME OS',
        'CFBundleIdentifier': 'com.prime.os.simulator',
        'CFBundleVersion': '1.0.0',
        'CFBundleShortVersionString': '1.0.0',
        'CFBundlePackageType': 'APPL',
        'CFBundleSignature': '????',
        'NSHumanReadableCopyright': 'Copyright © 2026 PRIME OS Project. All rights reserved.',
        'NSHighResolutionCapable': True,
        'NSSupportsAutomaticGraphicsSwitching': True,
        'LSMinimumSystemVersion': '11.0',
    },
)
