"""Gather the licence texts of everything a packaged build contains into one folder. Fails if a required one is
missing. Usage: python packaging/collect_licenses.py OUTPUT-FOLDER   (with the build's Python)."""
import os, shutil, sys, sysconfig
from importlib import metadata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACKAGES = ("rns", "cryptography", "cffi", "pycparser", "pyserial", "pyinstaller")
OPTIONAL = ("cffi", "pycparser")           # present only when cryptography needs them

NOTICE = """Alternet packaged builds contain:

  Alternet               Apache License 2.0                  Alternet-LICENSE.txt
  Reticulum (rns)        Reticulum License                   Reticulum-LICENSE.txt
  xterm.js               MIT                                 xterm.js-LICENSE.txt
  Python                 PSF License                         Python-LICENSE.txt
  cryptography, cffi, pycparser, pyserial                    files named after each
  PyInstaller bootloader GPL 2.0 with a bootloader exception files named pyinstaller-*

The Reticulum License is not Apache-2.0: among other conditions it forbids use in systems built to harm people
and use in creating AI training data. Read it before redistributing this package.

Native libraries that come with the Python used for the build (for example OpenSSL, ncurses, libffi, zlib, bzip2,
xz, SQLite, expat) are included under their own licences; see Python-LICENSE.txt and those projects.
"""


def find_python_license():
    places = [sysconfig.get_paths()["stdlib"], sys.base_prefix, os.path.join(sys.base_prefix, "Resources")]
    for folder in places:
        for name in ("LICENSE.txt", "LICENSE"):
            path = os.path.join(folder, name)
            if os.path.isfile(path):
                return path
    for path in ("/usr/share/doc/python%d.%d/copyright" % sys.version_info[:2],):
        if os.path.isfile(path):
            return path
    return None


def package_licenses(name):
    """{file name: path} of the licence files an installed distribution ships."""
    found = {}
    for f in metadata.distribution(name).files or []:
        parts = f.parts
        if not parts[0].endswith(".dist-info"):
            continue
        base = parts[-1]
        if base.upper().startswith(("LICENSE", "LICENCE", "COPYING", "NOTICE")):
            found[base] = str(f.locate())
    return found


# pyserial ships no licence file; its source files declare BSD-3-Clause and name the author
PYSERIAL = """pySerial
Copyright (c) 2001-2020 Chris Liechti <cliechti@gmx.net>
All Rights Reserved.
SPDX-License-Identifier: BSD-3-Clause

Redistribution and use in source and binary forms, with or without modification, are permitted provided that the
following conditions are met:

  * Redistributions of source code must retain the above copyright notice, this list of conditions and the
    following disclaimer.
  * Redistributions in binary form must reproduce the above copyright notice, this list of conditions and the
    following disclaimer in the documentation and/or other materials provided with the distribution.
  * Neither the name of the copyright holder nor the names of its contributors may be used to endorse or promote
    products derived from this software without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES,
INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL,
SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY,
WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE
USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
"""


def reticulum_header():
    """rns ships no separate licence file: its licence is the comment at the top of its source files."""
    path = str(metadata.distribution("rns").locate_file("RNS/__init__.py"))
    lines = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            if not line.startswith("#"):
                break
            lines.append(line[2:] if line.startswith("# ") else line[1:])
    text = "".join(lines)
    if "Reticulum License" not in text or "THE SOFTWARE IS PROVIDED" not in text:
        raise SystemExit("could not find the Reticulum License in %s" % path)
    return text


def collect(out):
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    shutil.copyfile(os.path.join(ROOT, "LICENSE"), os.path.join(out, "Alternet-LICENSE.txt"))
    shutil.copyfile(os.path.join(ROOT, "alternet", "web", "LICENSE-xterm.txt"), os.path.join(out, "xterm.js-LICENSE.txt"))
    python = find_python_license()
    if not python:
        raise SystemExit("could not find Python's licence file")
    shutil.copyfile(python, os.path.join(out, "Python-LICENSE.txt"))
    for name in PACKAGES:
        try:
            version = metadata.version(name)
        except metadata.PackageNotFoundError:
            if name in OPTIONAL:
                continue
            raise SystemExit("%s is not installed in the build Python" % name)
        files = package_licenses(name)
        if name == "rns":
            if files:
                for base, path in files.items():
                    shutil.copyfile(path, os.path.join(out, "Reticulum-" + base))
            with open(os.path.join(out, "Reticulum-LICENSE.txt"), "w", encoding="utf-8") as f:
                f.write("rns %s\n\n%s" % (version, reticulum_header()))
            continue
        if not files and name == "pyserial":
            with open(os.path.join(out, "pyserial-LICENSE.txt"), "w", encoding="utf-8") as f:
                f.write(PYSERIAL)
        elif not files:
            raise SystemExit("%s %s ships no licence file" % (name, version))
        for base, path in files.items():
            shutil.copyfile(path, os.path.join(out, "%s-%s" % (name, base)))
    with open(os.path.join(out, "README.txt"), "w", encoding="utf-8") as f:
        f.write(NOTICE)


if __name__ == "__main__":
    collect(sys.argv[1])
