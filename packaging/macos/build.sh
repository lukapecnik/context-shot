#!/usr/bin/env bash
# Build the signed macOS app and its DMG installer.
#
#   packaging/macos/build.sh
#
# Output:
#   dist/Context Shot.app
#   dist/Context-Shot-<version>.dmg
#
# Signing identity: set CODESIGN_IDENTITY to a name or SHA-1 hash from
# `security find-identity -v -p codesigning`, either in the environment or in
# packaging/macos/build.env (git-ignored; see build.env.example). Pin it there if
# you have more than one certificate: macOS ties the Screen Recording permission
# to the certificate, and the keychain's order can change. Otherwise the script
# uses the first "Developer ID Application" identity, then the first "Apple
# Development" one, and falls back to ad-hoc signing ("-") if there is neither.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
HERE="$ROOT/packaging/macos"
cd "$ROOT"

APP_NAME="Context Shot"
APP="dist/$APP_NAME.app"
VERSION="$(uv version --short)"
DMG="dist/Context-Shot-$VERSION.dmg"

find_identity() {
    security find-identity -v -p codesigning 2>/dev/null \
        | grep "\"$1" | head -n 1 | awk '{print $2}' || true
}

# Local settings, unless already set in the environment.
if [[ -z "${CODESIGN_IDENTITY:-}" && -f "$HERE/build.env" ]]; then
    # shellcheck source=/dev/null
    source "$HERE/build.env"
fi

IDENTITY="${CODESIGN_IDENTITY:-}"
if [[ -z "$IDENTITY" ]]; then
    IDENTITY="$(find_identity "Developer ID Application")"
fi
if [[ -z "$IDENTITY" ]]; then
    IDENTITY="$(find_identity "Apple Development")"
fi
if [[ -z "$IDENTITY" ]]; then
    IDENTITY="-"
    echo "warning: no signing certificate found, signing ad-hoc." >&2
    echo "         macOS will ask for Screen Recording again after every build." >&2
fi

if [[ "$IDENTITY" != "-" ]] \
    && ! security find-identity -v -p codesigning | grep -qF "$IDENTITY"; then
    echo "error: signing certificate not found in the keychain: $IDENTITY" >&2
    echo "       Set CODESIGN_IDENTITY in packaging/macos/build.env to one of these:" >&2
    security find-identity -v -p codesigning >&2
    exit 1
fi

echo "==> Building $APP_NAME $VERSION"
uv sync --quiet
uv run pyinstaller --noconfirm --clean \
    --distpath dist --workpath build/pyinstaller \
    "$HERE/context_shot.spec"
rm -rf "dist/$APP_NAME"  # PyInstaller's intermediate folder; the .app has it all

echo "==> Signing with identity $IDENTITY"
SIGN_ARGS=(--force --deep)
if [[ "$IDENTITY" != "-" ]]; then
    # Hardened runtime, which notarization requires. Not with ad-hoc signing: it
    # has no Team ID, so library validation would refuse to load libpython.
    SIGN_ARGS+=(--options runtime --entitlements "$HERE/entitlements.plist")
fi
if security find-identity -v -p codesigning | grep -F "$IDENTITY" | grep -q "Developer ID"; then
    SIGN_ARGS+=(--timestamp)  # needed for notarization
fi
codesign "${SIGN_ARGS[@]}" --sign "$IDENTITY" "$APP"
codesign --verify --deep --strict "$APP"

echo "==> Creating $DMG"
STAGING="build/dmg"
rm -rf "$STAGING" "$DMG"
mkdir -p "$STAGING"
cp -R "$APP" "$STAGING/"
ln -s /Applications "$STAGING/Applications"
hdiutil create -quiet -volname "$APP_NAME" -srcfolder "$STAGING" \
    -fs HFS+ -format UDZO -ov "$DMG"
codesign --force --sign "$IDENTITY" "$DMG"
rm -rf "$STAGING"

echo "==> Done"
echo "    App: $APP"
echo "    DMG: $DMG"
