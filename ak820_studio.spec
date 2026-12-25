# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller build for AK820 Studio.

Windows:  python -m PyInstaller --noconfirm --clean ak820_studio.spec
The one-file exe lands in dist/AK820Studio.exe. It is unsigned, so Windows
SmartScreen will ask for "More info" -> "Run anyway".
"""
from PyInstaller.utils.hooks import collect_dynamic_libs

# hidapi ships its native library inside the wheel; make sure it is bundled.
binaries = collect_dynamic_libs("hid")

a = Analysis(
    ["ak820_studio.py"],
    pathex=[],
    binaries=binaries,
    datas=[("assets/icon.png", "assets")],
    hiddenimports=["hid"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtWebChannel",
        "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtQuick3D", "PySide6.QtQuickWidgets",
        "PySide6.Qt3DCore", "PySide6.Qt3DRender", "PySide6.QtMultimedia", "PySide6.QtCharts",
        "PySide6.QtDataVisualization", "PySide6.QtBluetooth", "PySide6.QtNfc",
        "PySide6.QtPositioning", "PySide6.QtSerialPort", "PySide6.QtSql", "PySide6.QtTest",
        "tkinter", "numpy", "unittest", "pytest",
    ],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="AK820Studio",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    icon="assets/icon.ico",
)
