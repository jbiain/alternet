# 018 - Browser node (2026-11-30 to 2026-12-01)

## What changed
Until now a browser was only a screen: the web terminal runs `alternet open` on the gateway. At `/lab/` the client
runs in the visitor's own browser, on a Linux kernel compiled to WebAssembly (unkernel). Source and build notes:
`browser-node/`.

## Gains
- **Keys are created on the visitor's device.** The gateway no longer runs the client, so it does not see what is
  typed: it forwards the encrypted Reticulum traffic to the relay.
- **A real client with nothing to install**, on desktop and phone.
- **Much less server work per visitor:** a pipe instead of a client process and terminal on the gateway.
- **A local Linux** with about 300 BusyBox commands and Python.

## What it does not change
- The page and saved machine come from our server: visitors trust the code we serve.
- The server still sees addresses, timing and volume. The app host (ours, for the demos) sees what is done in an app.
- Everything goes through our pipe and relay: no offline or mesh use from the browser.
- It is a client only, gone when the tab closes: no stored identity, no serving or pinning sites.

## Measured
About 43 MB download. In headless Chrome on a Mac the menu appeared 1.5 s after Start on the live site and `mc`
opened in 4 to 5 s. Peak tab memory in tests: 435 to 710 MB. Messages passed between a phone and a computer.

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
6. Build steps are manual; the saved machine must be rebuilt after client changes.
7. `rns` is held below 1.6.1 (it broke node-to-node fetches); find the cause before upgrading.
