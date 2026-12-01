# Software in the Alternet browser node, and where to get its source

<!-- TEMPLATE: copied from y-0-x.com/lab/source/NOTICES.md. Replace the operator name and contact below, and host the files it names. Not legal advice. -->
Published by [operator name], which runs this gate. Contact: [contact address]
The files described here are in this folder, `/lab/source/`.

The page at `/lab/` runs a small Linux computer inside your browser. To do that it sends your browser
a set of files made by many people. This page lists them, says under which licences they come, and
tells you how to get the source code.

## 1. What is in the files you download

| Part | Files | Licence |
|---|---|---|
| unkernel 0.3.0-261130-3ef745b (loader, kernel bundle, GL and Vulkan helpers) | `pkg/*` | its own code GPL-2.0-or-later; page code and SDK MIT; see `pkg/LICENSE`, `pkg/LICENSE-MIT`, `pkg/THIRD-PARTY.md` |
| Linux kernel 7.3.4 with unkernel's patches (compiled to WebAssembly) | inside `pkg/unkernel.wasm` | GPL-2.0-only with the Linux syscall note |
| BusyBox 1.37.0 | inside `pkg/unkernel.wasm` and `alpine.erofs` | GPL-2.0-only |
| virglrenderer 1.3.0 with unkernel's patches, Emscripten runtime, musl, compiler-rt | `pkg/virgl.wasm`, `pkg/virgl.mjs` | virglrenderer MIT (one file BSD-3-Clause); Emscripten MIT; musl MIT; compiler-rt Apache-2.0 with LLVM exception; the glue code GPL-2.0-or-later |
| naga and Rust libraries | `pkg/kwvk-naga.wasm` | MIT or Apache-2.0 (Zlib, BSD-2-Clause for some) |
| Alpine Linux 3.24.4 root image (aarch64) | `alpine.erofs`, and the same packages in the saved machine | each package its own licence, listed in section 2 |
| Saved machine (memory and disk of a running system) | `vm.snap.gz` | contains the above plus the items in sections 2 and 5 |
| Terminal display xterm.js | `xterm.js`, `xterm.css` | MIT (`LICENSE-xterm.txt`) |
| Alternet client and page (`lab.js`, `index.html`, Python package `alternet`) | `lab.js`, `index.html`, inside `vm.snap.gz` | Apache-2.0 |
| Python 3.14.10 | inside `vm.snap.gz` | PSF-2.0 |
| Reticulum (`rns`) 1.5.7 | inside `vm.snap.gz` | Reticulum License (section 5) |
| cryptography 47.0.0 (Alpine package py3-cryptography) | inside `vm.snap.gz` | Apache-2.0 OR BSD-3-Clause |
| pyserial | not installed in the delivered machine (Reticulum lists it as a dependency); BSD-3-Clause if it is added later | |

## 2. Alpine packages in the saved machine (read from `/lib/apk/db/installed` of the live machine)

Alpine release 3.24.4, repository `https://dl-cdn.alpinelinux.org/alpine/v3.24/main`, 44 packages:

| Package | Version | Licence (as Alpine states it) |
|---|---|---|
| alpine-baselayout, alpine-baselayout-data | 3.7.2-r1 | GPL-2.0-only |
| alpine-keys | 2.6-r0 | MIT |
| alpine-release | 3.24.4-r0 | MIT |
| apk-tools, libapk | 3.0.9-r0 | GPL-2.0-only |
| busybox, busybox-binsh, ssl_client | 1.37.0-r31 | GPL-2.0-only |
| ca-certificates-bundle | 20261020-r0 | MPL-2.0 AND MIT |
| doas, doas-sudo-shim | 6.8.2-r8, 0.2.0-r0 | ISC |
| gdbm | 1.26-r0 | GPL-3.0-or-later |
| libbz2 | 1.0.8-r6 | bzip2-1.0.6 |
| libcrypto3, libssl3 | 3.5.9-r0 | Apache-2.0 |
| libexpat | 2.11.0-r0 | MIT |
| libffi | 3.8.2-r0 | MIT |
| libgcc, libstdc++ | 15.2.0-r5 | GPL-2.0-or-later AND LGPL-2.1-or-later (with the GCC Runtime Library Exception) |
| libncursesw, libpanelw, ncurses-terminfo-base | 6.6_p20260516-r0 | X11 |
| mpdecimal | 4.0.1-r0 | BSD-2-Clause |
| musl | 1.2.6-r3 | MIT |
| musl-utils | 1.2.6-r3 | MIT AND BSD-2-Clause AND GPL-2.0-or-later |
| py3-cffi (+pyc) | 2.0.0-r0 | MIT |
| py3-cparser (+pyc) | 3.0-r1 | BSD-3-Clause |
| py3-cryptography (+pyc) | 47.0.0-r0 | Apache-2.0 OR BSD-3-Clause |
| python3, python3-pyc, pyc, python3-pycache-pyc0 | 3.14.10-r2 | PSF-2.0 |
| python3-ndbm | 3.14.10-r3 | PSF-2.0 |
| readline | 8.3.3-r1 | GPL-3.0-or-later |
| scanelf | 1.3.9-r1 | GPL-2.0-only |
| sqlite-libs | 3.53.4-r0 | blessing |
| xz-libs | 5.8.4-r0 | GPL-2.0-or-later AND 0BSD AND Public-Domain AND LGPL-2.1-or-later |
| zlib | 1.3.2-r1 | Zlib |

(This list was read from the running saved machine. `alpine.erofs` is the base image the machine was built from; its list was not checked separately. The recipe files for the GPL packages are in `aports/`. Python's package in the machine is one build revision newer than the recipe saved here.)

## 3. Written offer of source code

The programs listed above under the GNU General Public License (GPL) and Lesser General Public
License (LGPL) are free software. You may receive their complete corresponding source code, which is
the source of the exact versions in these files, including our patches, build scripts and the
files that control compilation and installation.

**Where it is.** We keep a copy of all of it on this server, in the folder `/lab/source/`, and you
can download it from there at no charge. Filenames, versions, official upstream addresses and
sha256 checksums are in `SOURCES.md` there, and `SHA256SUMS` lets you check each file.

**Written offer.** If you cannot get it from that page, or if you would like it on a physical medium,
write to **[contact address]** and say which files you have. For at least **three years** from the day
you received those files, we will send you the complete corresponding source of the GPL and LGPL
parts in them. For a physical medium we may charge only what it costs us to make and post it. This offer
is valid for anyone who has received these files from us, and also for anyone who received them
from someone who got them from us.

The corresponding source of the kernel and unkernel programs is the file
`unkernel/unkernel-v0.3.0-261130-3ef745b.tar.gz` (the unkernel build scripts, kernel config, patches
and glue code) together with `linux/linux-7.3.4.tar.xz`.

## 4. How to rebuild

For the Alpine image, the kernel bundle and `pkg/`: the build instructions are in the unkernel archive
(`setup.sh`, `kernel/build.sh`, `guest/`, `gl/wasm/build.sh`, `vk/`). It needs Linux, Zig, LLVM 22.1.8
(with the patches in `kernel/patches/llvm`) ; the instructions there are the authority.

For the saved machine (`vm.snap.gz`): see `browser-node/README.md` in the Alternet source and the script
`browser-node/build-snapshot.sh` (it boots the kernel bundle in Node, installs the Alpine packages python3 and
py3-cryptography, adds `rns` and the Alternet client, and saves the memory). **That script has not been run
yet; it is untested.** The result of a rebuild will not be byte-identical to `vm.snap.gz`: Alpine
serves the current package versions on the day, and the guest's memory is not reproducible.

## 5. Reticulum

Reticulum is used under the Reticulum License. In short: it is the MIT licence plus two extra rules.
You must not use the software in any system that has, among its functions, the ability to purposefully
do harm to human beings, and you must not use it, directly or indirectly, to create an artificial
intelligence, machine learning or language model training dataset. The notice below must stay with
every copy or substantial portion. We ask you to respect these rules if you take the files from here.
Nothing on this site is meant for, or may be used for, those purposes.

Exact text of the licence (from the `LICENSE` of Reticulum 1.5.7, kept as `rns/LICENSE-Reticulum-1.5.7`;
the installed package, which has no LICENSE file, carries the same text with "2016-2025" as a header
comment in each `.py` file, and Python files are what is inside `vm.snap.gz`):

```
Reticulum License

Copyright (c) 2016-2026 Mark Qvist

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

- The Software shall not be used in any kind of system which includes amongst
  its functions the ability to purposefully do harm to human beings.

- The Software shall not be used, directly or indirectly, in the creation of
  an artificial intelligence, machine learning or language model training
  dataset, including but not limited to any use that contributes to the
  training or development of such a model or algorithm.

- The above copyright notice and this permission notice shall be included in
  all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## 6. Other licences, in short

- **Python** (PSF-2.0): free to use and redistribute; the PSF licence text and copyright notice must come with it.
  Python's licence text is in `/usr/lib/python3.14/` in the machine (`LICENSE.txt` upstream, in `Python-3.14.10.tar.xz` here).
- **cryptography** (Apache-2.0 OR BSD-3-Clause): permissive; keep the notices. Licence texts at
  https://github.com/pyca/cryptography (files `LICENSE.APACHE`, `LICENSE.BSD`).
- **xterm.js** (MIT): copyright the xterm.js authors, SourceLair and Christopher Jeffrey; text in `LICENSE-xterm.txt`.
- **Alternet** (Apache-2.0): the Alternet client and page. Its source is the Alternet repository
  (no GPL parts); [contact address] can supply it.
