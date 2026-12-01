#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

SKIP_ARCHIVE=0
CLEAN_BUILD=1

while [[ $# -gt 0 ]]; do
  case "$1" in
    --skip-archive)
      SKIP_ARCHIVE=1
      shift
      ;;
    --no-clean)
      CLEAN_BUILD=0
      shift
      ;;
    -h|--help)
      echo "Usage: $0 [--skip-archive] [--no-clean]"
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 1
      ;;
  esac
done

VERSION="$(uv run python -c 'import tomllib; print(tomllib.load(open("pyproject.toml","rb"))["project"]["version"])')"
RAW_ARCH="$(uname -m)"
case "$RAW_ARCH" in
  x86_64|amd64) ARCH_LABEL="x86_64" ;;
  aarch64|arm64) ARCH_LABEL="arm64" ;;
  *) ARCH_LABEL="$RAW_ARCH" ;;
esac

DIST_APP_DIR="$ROOT/dist/REALM Engine"
EXE_PATH="$DIST_APP_DIR/REALM Engine"
BROWSER_RUNTIME="$DIST_APP_DIR/browser-runtime"
ARCHIVE_PATH="$ROOT/dist/REALM-Engine-${VERSION}-linux-${ARCH_LABEL}.tar.gz"

PYI_FLAGS=(--noconfirm)
if [[ "$CLEAN_BUILD" -eq 1 ]]; then
  PYI_FLAGS+=(--clean)
fi

echo "==> Building REALM Engine (${VERSION}, Linux ${ARCH_LABEL}) with PyInstaller"
uv run --group desktop pyinstaller "${PYI_FLAGS[@]}" "$ROOT/packaging/realm-engine.spec"
test -x "$EXE_PATH"

echo "==> Staging pinned Browser Pilot Electron runtime for Linux ${ARCH_LABEL}"
uv run --frozen python "$ROOT/packaging/stage_browser_runtime.py" "$BROWSER_RUNTIME"
test -x "$BROWSER_RUNTIME/electron"

echo "==> Verifying Linux bundle hygiene (zero foreign .dll/.jar/.dylib files)"
FOREIGN_BINS="$(find "$DIST_APP_DIR" -type f \( -name "*.dll" -o -name "*.jar" -o -name "*.dylib" \) || true)"
if [[ -n "$FOREIGN_BINS" ]]; then
  echo "Error: Unexpected non-Linux binaries found in bundle:" >&2
  echo "$FOREIGN_BINS" >&2
  exit 1
fi

echo "==> Writing desktop launcher helpers inside bundle"
cp "$ROOT/features/ui/static/logo-512.png" "$DIST_APP_DIR/realm-engine.png"
cat > "$DIST_APP_DIR/start-realm.sh" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
exec "$HERE/REALM Engine" "$@"
EOF
chmod 0755 "$DIST_APP_DIR/start-realm.sh"

cat > "$DIST_APP_DIR/realm-engine.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=REALM Engine
Comment=Local-first AI Knowledge Engine
Exec=sh -c '"$(dirname "$1")/REALM Engine"' _ %k
Icon=realm-engine
Terminal=false
Categories=Office;Development;Education;
EOF

echo "==> Running headless smoke test on built Linux binary"
SMOKE_DIR="$(mktemp -d "${TMPDIR:-/tmp}/realm-smoke.XXXXXX")"
if ! "$EXE_PATH" --smoke-test --data-dir "$SMOKE_DIR"; then
  echo "Error: Linux smoke test failed. Diagnostic log:" >&2
  cat "$SMOKE_DIR/logs/realm-engine.log" "$SMOKE_DIR/realm-engine.log" 2>/dev/null || true
  rm -rf "$SMOKE_DIR"
  exit 1
fi
test -f "$SMOKE_DIR/knowledge_base/welcome.md"
rm -rf "$SMOKE_DIR"
echo "    Smoke test passed (server, /healthz, /, /static/ui.css, starter vault)"

find "$ROOT/dist" -maxdepth 1 -name "REALM-Engine-*-linux-*.tar.gz" -delete 2>/dev/null || true
if [[ "$SKIP_ARCHIVE" -eq 0 ]]; then
  echo "==> Creating portable Linux archive: $ARCHIVE_PATH"
  tar -C "$ROOT/dist" -czf "$ARCHIVE_PATH" "REALM Engine"
fi

echo ""
echo "Build complete:"
echo "  App dir: $DIST_APP_DIR ($(du -sh "$DIST_APP_DIR" | cut -f1))"
if [[ "$SKIP_ARCHIVE" -eq 0 ]]; then
  echo "  Archive: $ARCHIVE_PATH ($(du -sh "$ARCHIVE_PATH" | cut -f1))"
fi
