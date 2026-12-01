# PyInstaller recipe. Run through packaging/build.py, which collects the licence files first.
# macOS: a one-folder build wrapped in Alternet.app. Linux: a single executable file.
import os, re, sys
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

here = SPECPATH
root = os.path.dirname(here)
version = re.search(r'__version__ = "([^"]+)"', open(os.path.join(root, "alternet", "__init__.py")).read()).group(1)

# The package's own files ship as plain files too: web/ and labpage/ are served from them, netproxy.py is run by
# the Linux app sandbox, and a gateway hands out the source as /core.tgz.
datas = []
for folder, dirs, files in os.walk(os.path.join(root, "alternet")):
    dirs[:] = [d for d in dirs if d != "__pycache__" and not d.startswith(".")]
    for name in files:
        if not name.startswith(".") and not name.endswith(".pyc"):
            datas.append((os.path.join(folder, name), os.path.relpath(folder, root)))
datas += [(os.path.join(root, name), ".") for name in ("pyproject.toml", "README.md", "LICENSE")]
datas += [(os.path.join(here, "build", "licenses"), "licenses")]
# Reticulum finds its modules by listing .py files in its own folders, so those files must exist.
datas += collect_data_files("RNS", include_py_files=True)

a = Analysis([os.path.join(here, "entry.py")], pathex=[root], datas=datas,
             hiddenimports=collect_submodules("alternet") + collect_submodules("RNS"),
             # readline and gdbm are GPL libraries and are not needed; tkinter is unused
             excludes=["readline", "_gdbm", "dbm.gnu", "tkinter", "_tkinter"])
pyz = PYZ(a.pure)

if sys.platform == "darwin":
    exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="alternet", console=True, upx=False)
    folder = COLLECT(exe, a.binaries, a.datas, name="alternet", upx=False)
    BUNDLE(folder, name="Alternet.app", bundle_identifier="com.y-0-x.alternet", version=version,
           info_plist={"CFBundleName": "Alternet", "CFBundleDisplayName": "Alternet",
                       "CFBundleShortVersionString": version, "CFBundleVersion": version,
                       "LSBackgroundOnly": False, "LSUIElement": True})
else:
    exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], name="alternet", console=True, upx=False, strip=False)
