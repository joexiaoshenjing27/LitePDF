#!/usr/bin/env bash
set -euo pipefail

# Build LitePDF.app and a drag-to-Applications .dmg on macOS.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

PYTHON_BIN="${PYTHON_BIN:-python3}"
if [[ -x ".venv/bin/python" ]]; then
  PYTHON_BIN=".venv/bin/python"
fi

APP_VERSION="$("$PYTHON_BIN" -c 'import re, pathlib; m = re.search(r"__version__\s*=\s*\"([^\"]+)\"", pathlib.Path("__init__.py").read_text(encoding="utf-8")); print(m.group(1) if m else "1.3.0")')"
ARCH="$(uname -m)"
if [[ "$ARCH" == "arm64" ]]; then
  ARCH_LABEL="M-Series_arm64"
elif [[ "$ARCH" == "x86_64" ]]; then
  ARCH_LABEL="Intel_x86_64"
else
  ARCH_LABEL="Universal"
fi

echo "=== LitePDF macOS Builder v${APP_VERSION} (${ARCH_LABEL}) ==="

echo "[1/4] Generating Retina assets/app_icon.icns..."
ICONSET_DIR="$(mktemp -d)/LitePDF.iconset"
mkdir -p "$ICONSET_DIR"
SRC_PNG="assets/app_icon.png"
if command -v sips >/dev/null 2>&1 && command -v iconutil >/dev/null 2>&1; then
  sips -z 16 16     "$SRC_PNG" --out "$ICONSET_DIR/icon_16x16.png"      >/dev/null
  sips -z 32 32     "$SRC_PNG" --out "$ICONSET_DIR/icon_16x16@2x.png"   >/dev/null
  sips -z 32 32     "$SRC_PNG" --out "$ICONSET_DIR/icon_32x32.png"      >/dev/null
  sips -z 64 64     "$SRC_PNG" --out "$ICONSET_DIR/icon_32x32@2x.png"   >/dev/null
  sips -z 128 128   "$SRC_PNG" --out "$ICONSET_DIR/icon_128x128.png"    >/dev/null
  sips -z 256 256   "$SRC_PNG" --out "$ICONSET_DIR/icon_128x128@2x.png" >/dev/null
  sips -z 256 256   "$SRC_PNG" --out "$ICONSET_DIR/icon_256x256.png"    >/dev/null
  sips -z 512 512   "$SRC_PNG" --out "$ICONSET_DIR/icon_256x256@2x.png" >/dev/null
  sips -z 512 512   "$SRC_PNG" --out "$ICONSET_DIR/icon_512x512.png"    >/dev/null
  sips -z 1024 1024 "$SRC_PNG" --out "$ICONSET_DIR/icon_512x512@2x.png" >/dev/null
  iconutil -c icns "$ICONSET_DIR" -o "assets/app_icon.icns"
fi
rm -rf "$(dirname "$ICONSET_DIR")"

echo "[2/4] Building dist/LitePDF.app via PyInstaller..."
"$PYTHON_BIN" -m PyInstaller --clean --noconfirm build_mac.spec

APP_BUNDLE="dist/LitePDF.app"
if [[ ! -d "$APP_BUNDLE" ]]; then
  echo "ERROR: ${APP_BUNDLE} was not generated." >&2
  exit 1
fi

echo "[3/4] Verifying/applying ad-hoc code signature on ${APP_BUNDLE}..."
if ! codesign --verify --deep --strict "$APP_BUNDLE" >/dev/null 2>&1; then
  # Sign nested Mach-O binaries bottom-up instead of deprecated --deep re-signing.
  find "$APP_BUNDLE/Contents" -type f \( -name "*.dylib" -o -name "*.so" \) -exec codesign --force --sign - {} \;
  find "$APP_BUNDLE/Contents/Frameworks" -maxdepth 2 -type d -name "*.framework" -exec codesign --force --sign - {} \; 2>/dev/null || true
  codesign --force --sign - "$APP_BUNDLE/Contents/MacOS/LitePDF"
  codesign --force --sign - "$APP_BUNDLE"
fi
codesign --verify --deep --strict "$APP_BUNDLE"

echo "[4/4] Packaging drag-to-Applications DMG..."
mkdir -p installer_output
DMG_NAME="LitePDF_${APP_VERSION}_macOS_${ARCH_LABEL}.dmg"
DMG_PATH="installer_output/${DMG_NAME}"
rm -f "$DMG_PATH"

STAGE_DIR="$(mktemp -d)"
cp -R "$APP_BUNDLE" "${STAGE_DIR}/LitePDF.app"
ln -s /Applications "${STAGE_DIR}/Applications"

hdiutil create \
  -volname "LitePDF ${APP_VERSION}" \
  -srcfolder "$STAGE_DIR" \
  -ov \
  -format UDZO \
  "$DMG_PATH"

rm -rf "$STAGE_DIR"

echo "=== SUCCESS: ${DMG_PATH} ==="
