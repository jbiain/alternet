# 018 - Browser node (2026-11-30 to 2026-12-01)

## What changed
Until now a browser was only a screen: the web terminal runs `alternet open` on the gateway. At `/lab/` the client
runs in the visitor's own browser, on a Linux kernel compiled to WebAssembly (unkernel). Source and build notes:
`browser-node/`.

## Installing it on a gate (added 2026-12-01)
`alternet lab install` assembles `<gate home>/lab/`; `alternet lab status` reports on it; choice 7 of `alternet setup`
does the same. Steps and duties: [020-run-a-gate.md](020-run-a-gate.md), section 5.
- The kernel and other binaries are not in the repository. The installer downloads them and accepts only content
  matching hashes in `alternet/labsetup.py`. The saved machine comes only from `y-0-x.com`, unless you give your own
  with `--snapshot`.
- The gate needs a relay on the same machine, port 4242.
- Tried on macOS with a fresh home and local relay: install, the page starting in headless Chrome, and opening a local
  app from it.

## Gains
- **Keys are created on the visitor's device.** The gateway no longer runs the client, so it does not see what is
  typed: it forwards the encrypted Reticulum traffic to the relay.
- **A real client with nothing to install**, on desktop and phone.
- **Much less server work per visitor:** a pipe instead of a client process and terminal on the gateway.
- **A local Linux** with about 300 BusyBox commands and Python.

## What it does not change
- The page and saved machine come from the gate: visitors trust the code it serves.
- The gate still sees addresses, timing and volume. The app host sees what is done in an app (on y-0-x.com the demo apps
  are Y-0-X's).
- Everything goes through the pipe and relay of the gate that served the page: no offline or mesh use from the browser.
- It is a client only, gone when the tab closes: no stored identity, no serving or pinning sites.

## Measured
About 43 MB download (about 62 MB on the gate's disk). In headless Chrome on a Mac the menu appeared 1.5 s after Start
on the live site and `mc` opened in 4 to 5 s. Peak tab memory in tests: 435 to 710 MB. Messages passed between a phone and a computer.

## Limits in place
6 pipes at once, 2 per visitor, each at most 1 hour and 20 MB.

## Pending
1. **More tools in the shell** (git, nano, ...). Choose one:
   | Option | Trade-off |
   |---|---|
   | Include chosen tools in the saved machine (recommended) | Bigger download and more memory, with little free space left. Needs a rebuild |
   | Allow package downloads through the server | Install anything, but opens the server to more traffic and a second destination |
2. Key bar for phones (arrows, Esc, Tab), as on the main site. No rebuild needed.
3. Lower memory use (installed files on a read-only image instead of in memory).
4. Keep identity and app data in the browser between visits.
5. Legal check of GPL-2.0 and other licence duties before linking `/lab/` from the menu.
6. Run `browser-node/build-snapshot.sh` for the first time (it replaces build steps done by hand, and has never been
   run). The saved machine must be rebuilt after client changes; publishing a new one for others also means updating its hash
   in `labsetup.py`.
7. `rns` is held below 1.6.1 (it broke node-to-node fetches); find the cause before upgrading.
