#!/bin/sh
# Installs Alternet for the current user (or under $PREFIX). Copies files only: no service, no autostart, no root.
#   ./install.sh                  install under ~/.local
#   sudo PREFIX=/usr/local ./install.sh
#   ./install.sh --uninstall      remove those files (your Alternet home, ~/.alternet, is never touched)
set -eu
here=$(cd "$(dirname "$0")" && pwd)
prefix=${PREFIX:-"$HOME/.local"}
case $prefix in /*) ;; *) echo "PREFIX must be an absolute path" >&2; exit 1 ;; esac
case $prefix in *[\"\`\$\\%\|\&]*) echo "PREFIX contains a character a menu entry cannot hold" >&2; exit 1 ;; esac
bin="$prefix/bin/alternet"
desktop="$prefix/share/applications/alternet.desktop"
docs="$prefix/share/doc/alternet"

case "${1:-}" in
  "") ;;
  --uninstall)
    rm -f "$bin" "$desktop"
    rm -rf "$docs"
    echo "Removed Alternet from $prefix. Your keys and sites in ~/.alternet were left alone."
    exit 0 ;;
  *) echo "usage: install.sh [--uninstall]" >&2; exit 1 ;;
esac

mkdir -p "$prefix/bin" "$prefix/share/applications" "$docs"
# copy beside the target and rename, so an Alternet that is running is not disturbed
cp "$here/alternet" "$bin.new"
chmod 755 "$bin.new"
mv -f "$bin.new" "$bin"
sed "s|@BIN@|$bin|" "$here/alternet.desktop" > "$desktop"
rm -rf "$docs/licenses"
cp -R "$here/licenses" "$docs/licenses"
echo "Installed $bin"
echo "Start it with:  alternet setup     (or choose Alternet in your applications menu)"
case ":$PATH:" in
  *":$prefix/bin:"*) ;;
  *) echo "Note: $prefix/bin is not on your PATH yet; until it is, run:  $bin setup" ;;
esac
