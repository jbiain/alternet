#!/bin/bash
# Sign (and optionally notarise and staple) the unsigned macOS .dmg built by packaging/build.py.
#   sign_dmg.sh INPUT.dmg OUTPUT.dmg [--notarize KEYCHAIN-PROFILE]
# Identity: env ALTERNET_SIGN_IDENTITY (default below). The profile comes from
#   xcrun notarytool store-credentials PROFILE ...   (the password stays in the keychain, never in this script).
# The input is mounted read-only without a Finder window; nothing is uploaded unless --notarize is given.
set -eu

IDENTITY="${ALTERNET_SIGN_IDENTITY:-Developer ID Application: Y-O-X LTD (5CZ65SAG5A)}"
usage() { echo "usage: $0 INPUT.dmg OUTPUT.dmg [--notarize PROFILE]" >&2; exit 2; }
[ $# -eq 2 ] || { [ $# -eq 4 ] && [ "$3" = "--notarize" ]; } || usage
IN=$1; OUT=$2; PROFILE=${4:-}
[ -f "$IN" ] || { echo "no such file: $IN" >&2; exit 1; }
[ "$IN" != "$OUT" ] || { echo "INPUT and OUTPUT must differ" >&2; exit 2; }
case "$OUT" in /*) ;; *) OUT="$PWD/$OUT" ;; esac

WORK=$(mktemp -d "${TMPDIR:-/tmp}/alternet-sign.XXXXXX")
MNT="$WORK/mnt"; STAGE="$WORK/stage"; mkdir "$MNT" "$STAGE"
cleanup() {
  if [ -d "$MNT" ] && mount | grep -q " on $MNT "; then
    hdiutil detach -quiet "$MNT" || hdiutil detach -quiet -force "$MNT" || true
  fi
  rm -rf "$WORK"
}
trap cleanup EXIT INT TERM

echo "== mounting $IN read-only"
hdiutil attach -nobrowse -readonly -noverify -noautoopen -mountpoint "$MNT" "$IN" >/dev/null
ditto "$MNT" "$STAGE"            # Alternet.app, Applications link, Licenses, READ ME FIRST.txt
hdiutil detach -quiet "$MNT"
APP="$STAGE/Alternet.app"
[ -d "$APP" ] || { echo "Alternet.app not found in the image" >&2; exit 1; }

SIGN() { codesign --force --timestamp --options runtime --sign "$IDENTITY" "$@"; }

echo "== signing Mach-O files inside the app, deepest first"
LIST="$WORK/macho.txt"
find "$APP" -type f -print0 | xargs -0 file | grep -E ': .*Mach-O' | sed 's/: .*//' \
  | awk -F/ '{print NF "\t" $0}' | sort -rn | cut -f2- > "$LIST"
echo "   $(wc -l < "$LIST" | tr -d ' ') files"
MAIN="$APP/Contents/MacOS/alternet"
while IFS= read -r f; do
  [ "$f" = "$MAIN" ] && continue
  SIGN "$f"
done < "$LIST"

echo "== signing nested bundles, then the main executable and the app"
find "$APP/Contents" -type d \( -name '*.framework' -o -name '*.app' -o -name '*.bundle' \) -print \
  | awk -F/ '{print NF "\t" $0}' | sort -rn | cut -f2- | while IFS= read -r d; do SIGN "$d"; done
SIGN "$MAIN"
SIGN "$APP"

echo "== verifying"
codesign --verify --deep --strict --verbose=2 "$APP"
spctl --assess --type execute -vv "$APP" || echo "(spctl refusal is expected until the app is notarised)"

echo "== creating $OUT"
rm -f "$OUT"
hdiutil create -quiet -ov -volname Alternet -srcfolder "$STAGE" -format UDZO "$OUT"
SIGN "$OUT"
codesign --verify --verbose=2 "$OUT"

if [ -n "$PROFILE" ]; then
  echo "== notarising (uploads the dmg to Apple)"
  xcrun notarytool submit "$OUT" --wait --keychain-profile "$PROFILE"
  xcrun stapler staple "$OUT"
  xcrun stapler validate "$OUT"
  spctl --assess --type open --context context:primary-signature -vv "$OUT" || true
fi
echo "done: $OUT"
shasum -a 256 "$OUT"
