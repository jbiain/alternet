# 022 - Licence duties of the browser node

Research by the project, **not legal advice**; first checked 2026-12-01. Y-0-X publishes the source of what its `/lab` serves at https://y-0-x.com/lab/source/ (see `SOURCES.md` and `NOTICES.md` there). `browser-node/NOTICES-template.md` is the notice page to adapt.


**This is research notes by an AI assistant. It is not legal advice and has not been reviewed by a lawyer.
Section numbers are from the standard texts of these licences as I know them; check them against the texts.**

Situation: the operator (a UK company) puts the files on a web server; every visitor's browser downloads
them. That is "distribution" or "conveying" of copies for the licences below (the web download is a copy
sent to another person; most commentators treat serving a file this way as distribution).
Nothing here is about a network service where users only interact with a program (AGPL); none of the
software found is AGPL.

## GPL-2.0-only / GPL-2.0-or-later (Linux, BusyBox, apk-tools, scanelf, alpine-baselayout, unkernel code, parts of musl-utils, GCC runtime)

- **Section 1**: you may copy and distribute verbatim copies of the source if you keep the copyright notice,
  the notice of no warranty, and give recipients a copy of the licence. Put the GPL text next to the files (`pkg/LICENSE` has it).
- **Section 2**: modified versions (our kernel patches, Alpine's busybox patches) must carry notices of the changes and be
  licensed as a whole under the GPL, with no extra restrictions. 2(b): anything you distribute that contains or derives from the program
  must be licensed as a whole under the GPL. Mere aggregation on one medium or volume does not bring other works under it (end of section 2).
- **Section 3**: when you distribute the program in object/executable form you must either (a) ship the complete
  corresponding source with it, or (b) include a written offer, valid at least three years, to give any third party the source for
  no more than the cost of physically distributing it, or (c) pass on an offer you got (non-commercial only). "Complete corresponding source"
  means all source of all modules, plus interface definition files and the scripts that control compilation and installation.
  A source that is only a link to someone else's server is risky. This is why SOURCES.md has copies and NOTICES-DRAFT.md has the offer.
  Section 3 last paragraph: offering access to copy from a designated place counts, if the source can be copied from the same place equally.
- **Section 4**: you may not copy, modify, sublicense or distribute except as the licence says; breach ends your rights (but 4 of GPL-2.0 gives
  no cure period; GPL-3.0 section 8 does).
- **Section 6**: each recipient automatically gets the licence from the original licensors; you may not impose further restrictions on it.
  This matters for any "terms of use" on the page: they must not restrict what the GPL allows.
- **Section 7/8/12**: other obligations and conditions; nothing special for us.
- Linux's syscall note: programs using system calls are not made derivative works by that alone.

## GPL-3.0-or-later (gdbm, readline)

- **Section 4/5**: keep notices and licence text, give the licence to recipients, mark modifications (readline patches 001-003 are upstream's).
- **Section 6**: when conveying object code you must also convey the corresponding source: (a) with the object code,
  (b) with a written offer valid for three years (and as long as you offer spare parts or support), (c)-(e) only for occasional or peer-to-peer cases,
  or (d) from a place you control next to the object code, for as long as needed. Hosting the source on the same server satisfies 6(d).
- Section 6 "Installation Information" only applies to "User Products" (consumer devices); a web page is not that.
- **Section 8**: if you violate, rights return after 30 days from the first notice if it is your first violation and you stop within the time.
- Compatibility: GPL-3.0 and GPL-2.0-only cannot be combined into one work. Here they are separate programs in one image (aggregate). See "unclear" below for `python3-ndbm` linking gdbm.

## LGPL-2.1-or-later (libgcc, libstdc++, xz-libs for the whole package) and the GCC Runtime Library Exception

- **LGPL-2.1 section 4/6**: distribute with source or a three-year offer for the library and, for combined works, let users replace
  the library (provide object files or use a shared library mechanism, 6(b)). In the machine the libraries are shared objects, so a user can replace them by rebuilding the image.
- The GCC Runtime Library Exception (3.1) lets programs compiled with GCC use libgcc/libstdc++ without the combined work being GPL when
  "Eligible Compilation Process" is used. Alpine's package list mark is `GPL-2.0-or-later AND LGPL-2.1-or-later`; the exception text is in the gcc tarball (`COPYING.RUNTIME`).
- liblzma in xz is 0BSD/public domain; the GPL/LGPL parts are in the xz command-line tools. Source is collected anyway.

## MPL-2.0 (ca-certificates-bundle; wland protocol file)

- **Section 3.1-3.2**: when you distribute source files covered by the MPL in source form, they must stay under the MPL and you must tell recipients how to get the source;
  Executable form may be under other terms provided you tell recipients where the source is (3.2(a)) and don't restrict their rights to the source.
- **Section 3.3**: larger works combining MPL code may use other licences for the parts that are not MPL.
- **Section 3.4/3.5**: do not remove notices; if you cannot comply because of law you must say so.
- ca-certificates here is a bundle of certificates (data), sourced in `ca-certificates-20261020.tar.bz2`.

## MIT, ISC, BSD-2/3, Zlib, X11, 0BSD, blessing, bzip2, Public Domain

- Keep the copyright notice and permission notice in all copies or substantial portions (MIT, ISC, X11, Zlib: the notice may be in the documentation; BSD-2/3: in source and,
  for binary, "in the documentation and/or other materials" provided with the distribution).
- BSD-3-Clause (clause 3): do not use the authors' names to endorse or promote products derived from the software without permission.
- Zlib: do not misrepresent origin; altered versions must be marked.
- No source offer needed. The practical duty is a notice page. `THIRD-PARTY.md` in `pkg/` carries the MIT and BSD notices of virglrenderer, Emscripten, musl;
  the packages in the Alpine image keep theirs in the image (`/usr/share/licenses` and package documentation) only if packaged there; I did not check for each.
  Note: none were found under `/usr/share/licenses` except unkernel's folder (empty listing). A page with the copyright lines of each would be safer; see unclear list.

## Apache-2.0 (openssl 3.x libs, cryptography as an option, Alternet, compiler-rt with LLVM exception, naga option, zerocopy option)

- **Section 4**: give recipients a copy of the licence; keep modified files marked; keep copyright, patent, trademark and attribution notices in source form; if the work has a NOTICE file,
  reproduce its attribution notices in a NOTICE file or documentation or display.
- **Section 3**: patent licence ends for you if you sue over patents in the work.
- Apache-2.0 is compatible with GPL-3.0 but, per the FSF, not with GPL-2.0-only. Here they are separate programs (aggregate), so this is usually not an issue.

## PSF-2.0 (Python)

- Keep the PSF's copyright notice and licence agreement (items 2 and 4) in copies you distribute, and say what changes you made (item 3: "brief summary" of modifications).
- The licence is permissive and has no source offer. The Python licence text is in the interpreter's source tree; in the delivered machine I did not confirm that `LICENSE.txt` is present, so
  NOTICES-DRAFT.md directs people here.

## OFL-1.1 (Geist fonts, only in unkernel's own demo page, not in `/lab/`)

- Not used by `/lab/`: no duty found. If ever shipped: may use, embed and redistribute with the font software, keep the copyright and licence with it, do not sell the font alone, do not use Reserved Font Names for modified versions.

## Reticulum License

- Permission as MIT plus two conditions on use: no use "in any kind of system which includes amongst its functions the ability to purposefully do harm to human beings", and no use "directly or indirectly, in the creation of an artificial intelligence, machine learning or language model training dataset". The notice has to be included in all copies or substantial portions.
- A distributor must keep the notice with copies (NOTICES-DRAFT.md quotes it; the wheel itself has no LICENSE file, only a header in each file).
- It is not an OSI-approved licence and not in the SPDX list as a standard identifier. FSF/Debian would call the field-of-use restriction non-free. Whether the two restrictions bind downstream recipients: the text says "The Software shall not be used", so
  a plain reading says yes, as a condition of the permission, which means a downstream user who breaks them may lose the permission. They are not "further restrictions" a GPL project could accept, so Reticulum cannot be combined into one GPL-licensed work; here it is an
  unrelated Python library used from a separate program (see unclear list).

## Unclear and for a lawyer

1. **Is kernel + initramfs + apps one work?** `unkernel.wasm` bundles Linux (GPL-2.0-only), a base initramfs with BusyBox, kwemu (the aarch64 CPU emulator, GPL-2.0-or-later) and the data disk. The GPL says collections on one medium are not automatically one work (GPL-2.0 section 2, last paragraph), and the kernel
   syscall note helps user programs, but kwemu is linked into the same wasm as the kernel. Whether the whole `unkernel.wasm` has to be offered as one GPL-2.0 work (which it is anyway) is fine; what matters is
   whether Python, Reticulum and Alternet in `vm.snap.gz` (a memory image of a running machine mixing everything) are "derived" from the kernel. Normal practice (user space is an aggregate) says no.
2. **Snapshot as a distribution format.** `vm.snap.gz` is a memory dump with the kernel, programs and data together, not a normal package. What counts as the "corresponding source" of a memory image, and whether the build script alone (unrun, and not reproducible) is enough, is open.
3. **GPL for browser downloads.** Serving the file to a visitor is a copy delivered to them. GPL-2.0 3(a)/(b) and GPL-3.0 6(d) are written for that case; the offer should be reachable from the page the visitor sees (a visible link on `/lab/`). Whether the visitor's browser cache or the running copy raises any further duty is not settled in law that I know.
4. **unkernel's licence metadata**: npm `package.json` says `MIT AND GPL-2.0-only`, but its source headers (`SPDX-License-Identifier: GPL-2.0-or-later`) and THIRD-PARTY.md say GPL-2.0-or-later for its own code and MIT for SDK and page. `-only` and `-or-later` differ: under "or later" recipients may also choose GPL-3.0; under "only" they may not. For the distributor
   it is safest to follow GPL-2.0 terms (satisfies both) and ask the unkernel author to correct the metadata. Which file is under which licence needs checking file by file in the tag.
5. **Reticulum "no harm" and "no AI training" clauses**: how far "any kind of system which includes amongst its functions the ability to purposefully do harm" reaches in practice; whether the operator's own terms must pass them to every visitor, or only the notice; whether a visitor's browser tab that merely holds the code counts as "use" in training data
   if a crawler fetches `vm.snap.gz` (the operator might want a robots.txt and a statement); whether a clause like this is enforceable in the UK and as a condition or as a covenant.
   Also: this licence is incompatible with the GPL, so no GPL code may be merged into Reticulum or vice versa. Alternet (Apache-2.0) imports `RNS`; check that it is only an import of a separate library.
6. **GPL-3.0 libraries with a PSF/Apache program**: `python3-ndbm` (PSF) loads libgdbm (GPL-3.0-or-later); the Python `readline` module is GPL-3.0-or-later when linked. The Python binary or Alternet itself is not obliged to be GPL by being in one image, but a lawyer should say whether the in-process loading of these modules matters. We do not use them.
7. **GCC runtime**: confirm the exception applies to what Alpine builds with.
8. **Notices for permissive Alpine packages**: the image shows no licence texts in `/usr/share/licenses` (only unkernel's folder, empty). Alpine's own packages carry their license files in `/usr/share/licenses` only when the package installs them; check `/usr/share/doc/*/` and whether
   the notice page here is enough for MIT/BSD/ISC attribution.
9. **Versions and the source offer**: Alpine's `python3` in the image is `-r2` but the APKBUILD at tag v3.24.4 is `-r1`; `python3-ndbm` is `-r3`. The aports tag does not contain exactly the builds from the delivered image; Alpine's git history for 3.24-stable would. Python needs no source offer; for the GPL packages versions matched exactly.
10. **Linux source**: unkernel patches apply to commit 7595a62d45ee; I fetched `linux-7.3.4.tar.xz` from kernel.org and did not confirm the commit is the same tree. The kernel .config and the 41 patches are in the unkernel archive.
11. **Hosting the source folder**: GitHub/GitLab-generated archives are not byte-stable over time, so some hashes (unkernel, virglrenderer, wland) have no upstream checksum; the operator's copy is the reference. Keep it unchanged for at least three years after the last distribution (GPL-2.0 3(b)).
12. **Operator terms of service**: must not restrict GPL rights (GPL-2.0 sec 6, GPL-3.0 sec 10). A UK company may also face the Copyright, Designs and Patents Act as the jurisdiction for enforcement, and the licences' warranty disclaimers may be restricted by UK consumer law; ask counsel.
13. **Trademarks**: "Alpine Linux", "Reticulum", "Linux" and "BusyBox" are names; do not imply endorsement. Reticulum's maintainers publish a statement about implementations; stay precise that this runs the reference code.
