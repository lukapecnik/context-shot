# PyInstaller spec for the macOS app bundle.
#
# Run it through packaging/macos/build.sh, which also signs the app and makes the
# DMG. Building directly only gives an unsigned dist/Context Shot.app:
#
#   uv run pyinstaller --noconfirm packaging/macos/context_shot.spec

import tomllib
from pathlib import Path

ROOT = Path(SPECPATH).parents[1]  # noqa: F821 (SPECPATH is set by PyInstaller)
SRC = ROOT / "src"
RESOURCES = SRC / "context_shot" / "platforms" / "macos" / "resources"

with open(ROOT / "pyproject.toml", "rb") as f:
    VERSION = tomllib.load(f)["project"]["version"]

APP_NAME = "Context Shot"
BUNDLE_ID = "com.contextshot.app"

a = Analysis(  # noqa: F821
    [str(SRC / "context_shot" / "__main__.py")],
    pathex=[str(SRC)],
    datas=[
        (str(RESOURCES), "context_shot/platforms/macos/resources"),
    ],
    # Imported lazily in get_platform(), so list it to be safe.
    hiddenimports=["context_shot.platforms.macos"],
    excludes=["tkinter"],
)

pyz = PYZ(a.pure)  # noqa: F821

exe = EXE(  # noqa: F821
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name=APP_NAME,
    console=False,
    target_arch=None,  # the architecture of the build machine
)

coll = COLLECT(exe, a.binaries, a.datas, name=APP_NAME)  # noqa: F821

app = BUNDLE(  # noqa: F821
    coll,
    name=f"{APP_NAME}.app",
    icon=str(RESOURCES / "AppIcon.icns"),
    bundle_identifier=BUNDLE_ID,
    version=VERSION,
    info_plist={
        "CFBundleDisplayName": APP_NAME,
        "CFBundleShortVersionString": VERSION,
        "CFBundleVersion": VERSION,
        # Menu bar app: no Dock icon and no app menu.
        "LSUIElement": True,
        # ScreenCaptureKit's SCScreenshotManager needs macOS 14.
        "LSMinimumSystemVersion": "14.0",
        "NSHighResolutionCapable": True,
        "NSHumanReadableCopyright": "MIT License",
    },
)
