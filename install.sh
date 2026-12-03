#!/bin/sh
# Lontar installer for macOS and Linux. No git required.
#
#   curl -fsSL https://raw.githubusercontent.com/herbayulet/lontar/main/install.sh | sh
#   ... | sh -s -- --client claude
#   ./install.sh --local .          # dari folder repo sendiri
#
# Butuh Python 3.10+. Data tetap di ~/.agent-harness.
set -eu

REPO="herbayulet/lontar"
VERSION="${LONTAR_VERSION:-main}"
DEST="${LONTAR_HOME:-$HOME/.local/share/lontar}"
BIN="${LONTAR_BIN:-$HOME/.local/bin}"
CLIENT="opencode"
LOCAL=""

while [ $# -gt 0 ]; do
  case "$1" in
    --client) CLIENT="${2:-opencode}"; shift 2 ;;
    --local) LOCAL="${2:-.}"; shift 2 ;;
    --dest) DEST="$2"; shift 2 ;;
    --help|-h)
      sed -n '2,9p' "$0" | sed 's/^# \{0,1\}//'
      exit 0 ;;
    *) echo "opsi tidak dikenal: $1" >&2; exit 2 ;;
  esac
done

python_bin() {
  if [ -n "${LONTAR_PYTHON:-}" ]; then echo "$LONTAR_PYTHON"; return; fi
  for c in python3 python; do
    if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3,10) else 1)' 2>/dev/null; then
      echo "$c"; return
    fi
  done
  echo ""
}

PY="$(python_bin)"
if [ -z "$PY" ]; then
  echo "Lontar butuh Python 3.10+. Pasang dulu: https://www.python.org/downloads/" >&2
  exit 1
fi

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

if [ -n "$LOCAL" ]; then
  SRC="$(cd "$LOCAL" && pwd)"
else
  case "$VERSION" in
    v*) URL="https://codeload.github.com/$REPO/zip/refs/tags/$VERSION" ;;
    *)  URL="https://codeload.github.com/$REPO/zip/refs/heads/$VERSION" ;;
  esac
  echo "mengunduh $URL"
  curl -fsSL "$URL" -o "$TMP/lontar.zip"
  "$PY" -m zipfile -e "$TMP/lontar.zip" "$TMP/out"
  SRC="$(find "$TMP/out" -maxdepth 1 -type d -name 'lontar-*' | head -1)"
  if [ -z "$SRC" ]; then echo "arsip tidak berisi folder lontar" >&2; exit 1; fi
fi

mkdir -p "$DEST" "$BIN"
for d in src doc docs assets integrations README.md README.id.md LICENSE package.json; do
  [ -e "$SRC/$d" ] && cp -R "$SRC/$d" "$DEST/"
done
printf '%s\n' "$VERSION" > "$DEST/VERSION"

cat > "$BIN/lontar" <<EOF
#!/bin/sh
exec "$PY" "$DEST/src/lontar.py" "\$@"
EOF
chmod +x "$BIN/lontar"

echo "terpasang di $DEST"
echo "perintah: $BIN/lontar"
case ":$PATH:" in
  *":$BIN:"*) ;;
  *) echo "catatan: tambahkan $BIN ke PATH agar perintah 'lontar' bisa dipanggil dari mana saja." ;;
esac

case "$CLIENT" in
  none) ;;
  claude) "$BIN/lontar" install --claude ;;
  claude-code) "$BIN/lontar" install --claude-code ;;
  cursor) "$BIN/lontar" install --cursor ;;
  gemini) "$BIN/lontar" install --gemini ;;
  opencode) "$BIN/lontar" install --opencode ;;
  *) echo "client tidak dikenal: $CLIENT (pakai opencode, claude, claude-code, cursor, gemini, none)" >&2; exit 2 ;;
esac
