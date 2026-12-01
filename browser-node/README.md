# Browser node: an Alternet client inside a browser tab (experimental)

A Linux machine (unkernel, a Linux kernel compiled to WebAssembly) runs in the visitor's browser with Python,
Reticulum and Alternet already loaded. The page restores a saved copy of that machine, shows a menu, and runs
`alternet open` or a local shell inside it. A gate serves it at `/lab/`.

## Files

| File | Purpose |
|---|---|
| `../alternet/labpage/index.html`, `lab.js` | the page: restore, menu, terminal, network backend that only reaches the relay |
| `../alternet/labsetup.py` | assembles `<home>/lab/` on a gate: downloads, checks and unpacks |
| `../alternet/lab.py` | the server side: serves `<home>/lab/` at `/lab/` and pipes a WebSocket to the local relay |
| `preload.py` | runs inside the guest: waits for a menu choice, forks a fresh process per app |
| `build-snapshot.sh` | Linux build host: sandbox, checked downloads, temporary swap, saved machine, cleanup |
| `build.mjs` | run by the script under Node: boots the guest, installs everything, saves the machine |

## Installing it on a gate

The gate needs an initialised home and a relay on the same machine, port 4242 (the only place the pipe goes). Run
this as a user who can write to that home:

```sh
alternet lab install                          # --snapshot vm.snap.gz for your own build; --force to replace
alternet lab status
```

Add `--home PATH` before `lab` for a gateway home elsewhere. From Python: `alternet.labsetup.run(home)`.

It needs no root, uses only the standard library, and runs nothing it downloads. Each download is accepted only if it
matches a hash in `labsetup.py`:

| In `<home>/lab/` | From |
|---|---|
| `index.html`, `lab.js` | the installed package (`alternet/labpage/`) |
| `xterm.js`, `xterm.css`, `LICENSE-xterm.txt` | the installed package (`alternet/web/`) |
| `pkg/` | `dist/` of `unkernel@0.3.0-261130-3ef745b` from npm, with `LICENSE`, `LICENSE-MIT`, `THIRD-PARTY.md` |
| `alpine.erofs` | that unkernel release on GitHub, or `https://y-0-x.com/lab/alpine.erofs` if that fails |
| `vm.snap.gz` | your file, or the published `https://y-0-x.com/lab/vm.snap.gz` |
| `*.gz` | made locally, for browsers that accept gzip |

The folder is built next to `lab/` and renamed into place, so a failed run changes nothing. An existing folder is only
replaced with `--force`, as a whole. After updating Alternet, run it again with `--force` to update the page.

The published `vm.snap.gz` is one particular build, pinned by hash. If the file at that address is replaced, the
install refuses it until the hash in `labsetup.py` is updated.

The page shows the gate's name from `<home>/site.json` (served to it as `/lab/site.json`) and the host it came from.

### About the address `178.128.165.25:4242`

It is written into `preload.py`, so it is inside the saved machine, and into `lab.js`, which must agree. It is only a
label. The guest has no real network: the page turns that one connection into the WebSocket `/lab/relay` on its own
server, and `lab.py` pipes it to `127.0.0.1:4242`. The published saved machine therefore works unchanged on any gate,
and nothing is sent to that address. Do not change it, or existing saved machines stop working.

## Building your own saved machine

Needed after client changes you want in the browser, because the saved machine contains the client as it was at build
time. On an Ubuntu 24.04 host (x86_64; arm64 is accepted but has never been tried), from a checkout:

```sh
sudo apt-get install curl xz-utils
sudo sh browser-node/build-snapshot.sh /root/vm.snap.gz
```

Then copy the file to the gate and run `alternet lab install --snapshot vm.snap.gz --force`.

**This script has not been run yet.** It replaces separate steps that did work by hand; only its shell syntax, input
checks and client packing were checked, on macOS. Try it first on a disposable host.

It needs about 400 MB of free memory, adds 1 GB of swap for the run, and the build itself took about two minutes by
hand (sending the client into the machine now adds some). It:

- creates the user `unklab` and the folder `/var/lib/unklab`, and removes both on any exit, with the swap file;
- runs downloads and the build as that user in a systemd sandbox: 400 MB memory, half a processor, a time limit, no
  access to local or private networks or to the host's own addresses;
- checks Node, unkernel, the Alpine image and the Reticulum wheel against hashes in the script. The Alpine packages
  `python3` and `py3-cryptography` are checked by `apk`'s signatures and are whatever version Alpine serves that day;
- packs only `alternet/*.py` from your checkout and types it into the guest, which sees no other host file. To use a
  published archive instead, set `CLIENT_URL` (and `CLIENT_SHA256`); a gate's `/core.tgz` is made anew per request, so
  its hash may differ each time;
- keeps the services in `NO_SWAP_UNITS` out of swap while it runs.

Other settings (`WORK`, `SWAP_FILE`, `SOURCE_DIR`, `DNS`, `BUILD_SECONDS`) are described at the top of the script.

**Leftovers.** If the script was killed with `kill -9` or the host restarted during a run, remove them as root, after
checking that they are from this script: `systemctl stop 'unklab-build-*'`, `swapoff /swap-unklab`,
`rm /swap-unklab`, `userdel unklab`, `rm -rf /var/lib/unklab`, `sysctl vm.swappiness=60` (the Ubuntu default).

## Licences

Third-party binaries and the saved machine are not in this repository. **If you host these files you distribute them to
every visitor, and meeting their licences is your responsibility.** This has not had a legal review.

- unkernel: its own code GPL-2.0-or-later and MIT (its npm metadata says `MIT AND GPL-2.0-only`). Its kernel bundle
  holds the Linux kernel and BusyBox (GPL-2.0); see `pkg/THIRD-PARTY.md` for the rest. GPL-2.0 asks distributors to
  provide the corresponding source; a link to someone else's repository may not be enough.
- `alpine.erofs` and the saved machine: Alpine Linux packages, each under its own licence (several GPL), and in the
  saved machine also Python, `cryptography`, Alternet (Apache-2.0) and Reticulum.
- Reticulum uses the Reticulum License, which is not a standard open-source licence: it forbids use in systems built to
  harm people and use for AI training data, and its notice must travel with copies.
- xterm.js: MIT.

## Rules that keep it safe

- Nothing creates keys before the machine is saved, and every app process reseeds Python's random generator:
  saved memory is identical for every visitor.
- The page and the server both allow one network destination, the relay.
- The saved machine runs in every visitor's browser: only serve one you built or whose hash you trust.
