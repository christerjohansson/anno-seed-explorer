# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec for Anno 1800 Map Seed Explorer (onedir, windowed/tray).

Build via packaging/build_release.ps1 (recommended) or directly:
    .venv\\Scripts\\python.exe -m PyInstaller --noconfirm --clean packaging\\Anno1800SeedExplorer.spec
Output: dist\\Anno1800SeedExplorer\\Anno1800SeedExplorer.exe (+ _internal\\)
"""

from pathlib import Path

ROOT = Path(SPECPATH).resolve().parent
VERSION = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
PARTS = [int(p) for p in VERSION.split(".") if p.isdigit()]
PARTS = (PARTS + [0, 0, 0, 0])[:4]

BUILD_DIR = ROOT / "build"
BUILD_DIR.mkdir(parents=True, exist_ok=True)

# Generate the Windows version resource from the template (single source: VERSION).
_template = (ROOT / "packaging" / "version_info.txt.template").read_text(encoding="utf-8")
VERSION_FILE = BUILD_DIR / "version_info.txt"
VERSION_FILE.write_text(
    _template.replace("{{VERSION}}", VERSION).replace("{{VERSION_TUPLE}}", ", ".join(str(p) for p in PARTS)),
    encoding="utf-8",
)

a = Analysis(
    [str(ROOT / "run.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=[
        (str(ROOT / "frontend"), "frontend"),
        (str(ROOT / "seedfinder_data"), "seedfinder_data"),
        (str(ROOT / "backend" / "island_meta.json"), "backend"),
        (str(ROOT / "packaging" / "icon.ico"), "assets"),
        (str(ROOT / "packaging" / "icon.png"), "assets"),
        (str(ROOT / "VERSION"), "."),
    ],
    hiddenimports=[
        "backend.app",
        "backend.engine",
        "backend.i18n",
        "backend.paths",
        "backend.renderer",
        "backend.storage",
        "python_multipart",
        "multipart",
    ],
    hookspath=[],
    runtime_hooks=[],
    excludes=[
        "tkinter",
        "matplotlib",
        "scipy",
        "IPython",
        "notebook",
        "jupyter",
        "PyQt5",
        "PyQt6",
        "PySide2",
        "PySide6",
        "pytest",
    ],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Anno1800SeedExplorer",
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
    icon=str(ROOT / "packaging" / "icon.ico"),
    version=str(VERSION_FILE),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="Anno1800SeedExplorer",
)
