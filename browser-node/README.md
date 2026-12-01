# Browser node: an Alternet client inside a browser tab (experimental)

Source for https://y-0-x.com/lab/. A Linux machine (unkernel, a Linux kernel compiled to WebAssembly) runs in the
visitor's browser with Python, Reticulum and Alternet already loaded. The page restores a saved copy of that
machine, shows a menu, and runs `alternet open` or a local shell inside it.

## Files

| File | Purpose |
|---|---|
| `page/index.html`, `page/lab.js` | the page: restore, menu, terminal, network backend that only reaches the relay |
| `preload.py` | runs inside the guest: waits for a menu choice, forks a fresh process per app |
| `build.mjs` | boots the guest under Node, installs everything, saves the machine (`vm.snap`) |
| `setup.sh` | downloads Node and unkernel on the build host and checks their checksums |
| `sandbox.sh`, `withswap.sh` | Linux build host: unprivileged, capped sandbox, and temporary swap that is removed on exit |

The server side is `alternet/lab.py`: it serves `<home>/lab/` at `/lab/` and pipes a WebSocket to the local relay.

## Not in this repository

Third-party binaries and the saved machine are not committed. The served `<home>/lab/` folder holds:

- `index.html`, `lab.js` (from `page/`)
- `xterm.js`, `xterm.css` (from `../alternet/web/`)
- `pkg/` : the `dist/` folder of `unkernel@0.3.0-261130-3ef745b` from npm, with its `LICENSE`, `LICENSE-MIT`, `THIRD-PARTY.md`
- `alpine.erofs` : the Alpine image from that unkernel release (SHA-256 begins `b7f5c84d35dbcb99`)
- `vm.snap.gz` : `gzip -9` of the machine saved by `build.mjs`

Optional `.gz` copies next to `.wasm` and `.mjs` files are sent to browsers that accept gzip.
unkernel is GPL-2.0 and MIT, and the guest contains the Linux kernel and Alpine packages: if you host these files,
meeting their licences is your responsibility. This has not had a legal review.

## Building

`build.mjs` expects the paths under `/var/lib/unklab` that `sandbox.sh` creates. As root on an Ubuntu 24.04 host:
run `sandbox.sh`; copy `setup.sh`, `preload.py`, `build.mjs` and `alpine.erofs` into `/var/lib/unklab`; run
`setup.sh` through `/root/unklab.sh`; then run `withswap.sh <URL of the rns 1.5.7 wheel>`. It needs about 400 MB of
free RAM, adds 1 GB of swap for the run, and takes about two minutes. Remove the `unklab` user afterwards.

The relay address `178.128.165.25:4242` is written into `preload.py` and `page/lab.js`; change both for another relay.
The saved machine contains the Alternet version served at build time, so rebuild it after client changes.

## Rules that keep it safe

- Nothing creates keys before the machine is saved, and every app process reseeds Python's random generator:
  saved memory is identical for every visitor.
- The page and the server both allow one network destination, the relay.
