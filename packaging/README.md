# Downloadable packages

Alternet runs on macOS and Linux. **Windows is not supported**: the terminal browser, apps and web terminal need
Unix terminals (`pty`, `termios`), and no Windows package is built.

## Build

A package is built on the system it is for; there is no cross-building. Use a fresh virtual environment with
Python 3.9 or later:

```sh
python3 -m venv /tmp/alternet-build
/tmp/alternet-build/bin/pip install "rns>=1.5,<1.6.1" "pyinstaller==6.22.3"
/tmp/alternet-build/bin/python packaging/build.py
```

Results are in `packaging/dist/` (intermediate files in `packaging/build/`; both are ignored by git):

| system | files |
| --- | --- |
| macOS | `Alternet-VERSION-macos-ARCH.dmg` |
| Linux | `alternet-VERSION-linux-ARCH.tar.gz`, and `alternet_VERSION_ARCH.deb` where `dpkg-deb` exists |

Each build also writes a `SHA256SUMS-...` file. The architecture is that of the build machine and its Python: an
Apple silicon build does not run on Intel Macs. A Linux build needs a C library at least as new as the build
machine's (built on Ubuntu 24.04 that means glibc 2.39, so not Ubuntu 22.04 or Debian 12; build on an older
system to support those). Build releases with a Python you may redistribute, such as the one the GitHub workflow
uses.

Check a build (uses temporary homes, talks only to this machine, stops everything it starts):

```sh
# macOS
packaging/build/pyinstaller/Alternet.app/Contents/MacOS/alternet --version
python3 packaging/smoke_test.py "$PWD/packaging/build/pyinstaller/Alternet.app/Contents/MacOS/alternet"
# Linux
python3 packaging/smoke_test.py packaging/build/pyinstaller/alternet
```

## Install: macOS

1. Open the `.dmg` and drag **Alternet** to **Applications**.
2. Open it. The app is **not signed with an Apple Developer ID and not notarised**, so Gatekeeper refuses the first
   time, saying Apple could not verify it. On macOS 15 and later: open **System Settings > Privacy & Security**,
   scroll to **Security**, click **Open Anyway**, then open the app again and confirm. On older versions,
   Control-click the app and choose **Open**. Only do this for a copy from a source you trust; compare its
   SHA-256 with the published one (`shasum -a 256 Alternet-*.dmg`).
3. A Terminal window opens with the setup menu. Closing the window stops whatever the menu started.

Command line: `/Applications/Alternet.app/Contents/MacOS/alternet --help`.

Removing the app leaves your keys and sites in `~/.alternet`.

## Install: Linux

```sh
tar -xzf alternet-*-linux-*.tar.gz && cd alternet-*-linux-*/
./install.sh                    # copies into ~/.local; no root, no service
alternet setup                  # or pick Alternet in the applications menu
./install.sh --uninstall        # keeps ~/.alternet
```

Or `sudo apt install ./alternet_*.deb`. Running other people's apps locally, or hosting apps, also needs
`bubblewrap`.

## Releases

`.github/workflows/release.yml` builds and smoke-tests both systems. Started by hand it only keeps the packages as
workflow artifacts. Pushing a tag `vVERSION` (matching `alternet/__init__.py`) also attaches them to a **draft**
GitHub Release, which someone then reviews and publishes.

## What is inside, and licences

The packages contain Python, Reticulum, cryptography, pyserial, xterm.js and Alternet; the licence texts are
collected by `collect_licenses.py` into the package (`Licenses/` on the disk image, `licenses/` in the Linux
archive, `/usr/share/doc/alternet/licenses` from the `.deb`). The Reticulum License is not an ordinary open-source
licence: it restricts some uses. The GPL libraries readline and gdbm are deliberately left out.

Nothing in the packages installs a system service or starts anything at login.
