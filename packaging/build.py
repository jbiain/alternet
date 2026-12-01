"""Build the downloadable package for the system this runs on. Results go to packaging/dist/.

  python packaging/build.py          (the Python needs: pip install "rns>=1.5,<1.6.1" pyinstaller)

macOS  -> Alternet-VERSION-macos-ARCH.dmg containing Alternet.app
Linux  -> alternet-VERSION-linux-ARCH.tar.gz (binary, install.sh, desktop entry) and a .deb where dpkg-deb exists
Windows is not supported: Alternet needs Unix terminals (pty, termios)."""
import glob, hashlib, os, platform, re, shutil, subprocess, sys, tarfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BUILD, DIST = os.path.join(HERE, "build"), os.path.join(HERE, "dist")
PYI = os.path.join(BUILD, "pyinstaller")
sys.path.insert(0, HERE)
from collect_licenses import collect


def run(*cmd, **kw):
    print("+ " + " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True, **kw)


def version():
    with open(os.path.join(ROOT, "alternet", "__init__.py")) as f:
        return re.search(r'__version__ = "([^"]+)"', f.read()).group(1)


def freeze(licenses):
    shutil.rmtree(PYI, ignore_errors=True)
    run(sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--log-level", "WARN",
        "--distpath", PYI, "--workpath", os.path.join(BUILD, "work"), os.path.join(HERE, "alternet.spec"))


def build_macos(ver, licenses):
    arch = platform.machine()
    app = os.path.join(PYI, "Alternet.app")
    run("codesign", "--verify", "--deep", "--strict", app)            # PyInstaller signs ad hoc; check it is intact
    stage = os.path.join(BUILD, "dmg")
    shutil.rmtree(stage, ignore_errors=True)
    os.makedirs(stage)
    run("ditto", app, os.path.join(stage, "Alternet.app"))
    os.symlink("/Applications", os.path.join(stage, "Applications"))
    shutil.copytree(licenses, os.path.join(stage, "Licenses"))
    shutil.copyfile(os.path.join(HERE, "macos", "READ ME FIRST.txt"), os.path.join(stage, "READ ME FIRST.txt"))
    dmg = os.path.join(DIST, "Alternet-%s-macos-%s.dmg" % (ver, arch))
    run("hdiutil", "create", "-quiet", "-ov", "-volname", "Alternet", "-srcfolder", stage, "-format", "UDZO", dmg)
    return [dmg]


def build_linux(ver, licenses):
    arch = platform.machine()
    name = "alternet-%s-linux-%s" % (ver, arch)
    stage = os.path.join(BUILD, name)
    shutil.rmtree(stage, ignore_errors=True)
    os.makedirs(stage)
    binary = os.path.join(PYI, "alternet")
    shutil.copy2(binary, os.path.join(stage, "alternet"))
    for f in ("install.sh", "alternet.desktop", "README.txt"):
        shutil.copy(os.path.join(HERE, "linux", f), os.path.join(stage, f))
    os.chmod(os.path.join(stage, "install.sh"), 0o755)
    shutil.copytree(licenses, os.path.join(stage, "licenses"))

    def root_owned(info):
        info.uid = info.gid = 0
        info.uname = info.gname = "root"
        return info

    archive = os.path.join(DIST, name + ".tar.gz")
    with tarfile.open(archive, "w:gz") as tar:
        tar.add(stage, arcname=name, filter=root_owned)
    made = [archive]
    if shutil.which("dpkg-deb"):
        made.append(build_deb(ver, binary, licenses))
    return made


def build_deb(ver, binary, licenses):
    arch = subprocess.check_output(["dpkg", "--print-architecture"], text=True).strip()
    libc = platform.libc_ver()[1]                  # the binary needs at least the C library it was built against
    pkg = os.path.join(BUILD, "deb")
    shutil.rmtree(pkg, ignore_errors=True)
    for d in ("DEBIAN", "usr/bin", "usr/share/applications", "usr/share/doc/alternet"):
        os.makedirs(os.path.join(pkg, d))
    shutil.copy(binary, os.path.join(pkg, "usr/bin/alternet"))
    os.chmod(os.path.join(pkg, "usr/bin/alternet"), 0o755)
    with open(os.path.join(HERE, "linux", "alternet.desktop")) as f:
        desktop = f.read().replace("@BIN@", "/usr/bin/alternet")
    with open(os.path.join(pkg, "usr/share/applications/alternet.desktop"), "w") as f:
        f.write(desktop)
    shutil.copytree(licenses, os.path.join(pkg, "usr/share/doc/alternet/licenses"))
    with open(os.path.join(pkg, "DEBIAN/control"), "w") as f:
        f.write("Package: alternet\nVersion: %s\nArchitecture: %s\nSection: net\nPriority: optional\n"
                "Maintainer: Alternet contributors <we@y-0-x.com>\nDepends: libc6 (>= %s)\nSuggests: bubblewrap\n"
                "Homepage: https://github.com/jbiain/alternet\n"
                "Description: terminal-first decentralised network of signed sites and apps\n"
                " Run \"alternet setup\" for a guided menu.\n" % (ver, arch, libc or "2.34"))
    for root, dirs, files in os.walk(pkg):
        for d in dirs:
            os.chmod(os.path.join(root, d), 0o755)
    out = os.path.join(DIST, "alternet_%s_%s.deb" % (ver, arch))
    run("dpkg-deb", "--build", "--root-owner-group", pkg, out)
    return out


def main():
    if sys.platform == "darwin":
        target = build_macos
    elif sys.platform.startswith("linux"):
        target = build_linux
    else:
        raise SystemExit("Only macOS and Linux can be packaged: Alternet needs Unix terminals (pty, termios).")
    ver = version()
    shutil.rmtree(DIST, ignore_errors=True)
    os.makedirs(DIST)
    licenses = os.path.join(BUILD, "licenses")
    collect(licenses)
    freeze(licenses)
    made = target(ver, licenses)
    with open(os.path.join(DIST, "SHA256SUMS-%s-%s" % (sys.platform, platform.machine())), "w") as sums:
        for path in made:
            with open(path, "rb") as f:
                sums.write("%s  %s\n" % (hashlib.sha256(f.read()).hexdigest(), os.path.basename(path)))
            print("built %s (%.1f MB)" % (os.path.relpath(path, ROOT), os.path.getsize(path) / 1e6))


if __name__ == "__main__":
    main()
