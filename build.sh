#!/bin/zsh
# Build "Mesh Mix-S2C.app".
#
#   ./build.sh            build app + bundled engine
#   ./build.sh --app      rebuild only the Swift app (reuse the engine build)
#   ./build.sh --install  also copy the app to /Applications
#   ./build.sh --zip      also make the release download (dist/MeshMix-S2C-<version>-macOS-arm64.zip)
set -euo pipefail
ROOT="${0:A:h}"
cd "$ROOT"
APP_NAME="Mesh Mix-S2C"
DIST="$ROOT/dist"
APP="$DIST/$APP_NAME.app"
PY="$ROOT/.venv/bin/python"
ONLY_APP=0
INSTALL=0
ZIP=0
for a in "$@"; do
  case "$a" in
    --app) ONLY_APP=1 ;;
    --install) INSTALL=1 ;;
    --zip) ZIP=1 ;;
  esac
done
VERSION="$(tr -d '[:space:]' < "$ROOT/VERSION")"

mkdir -p "$DIST" app/build

echo "==> Compiling Swift app"
swiftc -parse-as-library -O -swift-version 5 -target arm64-apple-macos14.0 \
  app/Sources/*.swift -o app/build/ManifoldMeshMix

if [[ $ONLY_APP -eq 0 || ! -d "$ROOT/engine/build/dist/mmm-engine" ]]; then
  echo "==> Freezing conversion engine (PyInstaller)"
  "$PY" -m PyInstaller --noconfirm --clean --log-level WARN \
    --distpath "$ROOT/engine/build/dist" --workpath "$ROOT/engine/build/work" \
    "$ROOT/engine/mmm-engine.spec"
fi

echo "==> Assembling bundle"
rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"
cp app/Info.plist "$APP/Contents/Info.plist"
# macOS wants plain numbers here, so a test build ("2.0.0-test.1") keeps its
# full version in MMSFullVersion, which the updater reads
/usr/libexec/PlistBuddy -c "Set :CFBundleShortVersionString ${VERSION%%-*}" "$APP/Contents/Info.plist"
/usr/libexec/PlistBuddy -c "Add :MMSFullVersion string $VERSION" "$APP/Contents/Info.plist"
cp app/build/ManifoldMeshMix "$APP/Contents/MacOS/ManifoldMeshMix"
cp app/Resources/AppIcon.icns "$APP/Contents/Resources/AppIcon.icns"
cp app/Resources/install-update.sh "$APP/Contents/Resources/install-update.sh"
cp THIRD_PARTY_NOTICES.md "$APP/Contents/Resources/"
[[ -f LICENSE ]] && cp LICENSE "$APP/Contents/Resources/"
ditto "$ROOT/engine/build/dist/mmm-engine" "$APP/Contents/Resources/engine"
# the Fusion add-in (MIT), which Settings → Advanced can install into Fusion
mkdir -p "$APP/Contents/Resources/fusion_addin"
rsync -a --exclude '__pycache__' --exclude '*.pyc' --exclude 'trial.json*' --exclude '.DS_Store' \
  "$ROOT/fusion_addin/MeshMixS2C/" "$APP/Contents/Resources/fusion_addin/MeshMixS2C/"
# the FreeCAD add-on, to copy into FreeCAD by hand (README.md, "FreeCAD add-on")
mkdir -p "$APP/Contents/Resources/freecad_addon"
rsync -a --exclude '__pycache__' --exclude '*.pyc' --exclude '.DS_Store' \
  "$ROOT/freecad_addon/MeshMixS2C" "$APP/Contents/Resources/freecad_addon/"

echo "==> Signing (ad-hoc)"
codesign --force --deep --sign - "$APP" >/dev/null 2>&1 || codesign --force --deep --sign - "$APP"

echo "==> Smoke test"
"$APP/Contents/Resources/engine/mmm-engine" version

if [[ $ZIP -eq 1 ]]; then
  echo "==> Zipping the release download"
  ZIPFILE="$DIST/MeshMix-S2C-$VERSION-macOS-arm64.zip"
  rm -f "$ZIPFILE"
  ditto -c -k --keepParent "$APP" "$ZIPFILE"
  echo "Built $ZIPFILE"
fi

if [[ $INSTALL -eq 1 ]]; then
  echo "==> Installing to /Applications"
  rm -rf "/Applications/$APP_NAME.app"
  ditto "$APP" "/Applications/$APP_NAME.app"
fi
du -sh "$APP"
echo "Built $APP"
