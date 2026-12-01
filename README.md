# Alternet

**Alternet is its own network. Gates let the internet in, and anyone can run one.**

Computers running Alternet publish signed text sites and terminal apps and copy them to one another. This is not the
web: nodes talk over [Reticulum](https://reticulum.network/), directly on a local network or across the internet
through relays. A web browser gets in through a gate.

| Role | What it does | Guide |
|---|---|---|
| **Node** | holds your keys; publishes, reads, keeps copies, hosts apps | [join the network](docs/019-join-the-network.md) |
| **Relay** | passes traffic between nodes that cannot reach each other directly | [run a relay](docs/021-run-a-relay.md) |
| **Gate** | a web server that shows the network to ordinary browsers | [run a gate](docs/020-run-a-gate.md) |

[y-0-x.com](https://y-0-x.com/) is **one gate**, run by the company Y-0-X. Y-0-X also runs the relay and starting page
the program uses by default. You can use others instead.

Status: **prototype**, version 0.1, macOS and Linux (no Windows).

## What is good

- **Sites are signed and content-addressed.** A reader checks the signature and every block, so a relay or a copy
  does not have to be trusted for content.
- **Copies keep a site alive.** Another node can keep it and serve it while the publisher is offline, or you can carry
  it on a USB stick.
- **No accounts and no name registry.** Your key is your identity.
- **Ordinary computers are enough.** Python, with one direct dependency, Reticulum (which brings `cryptography` and
  `pyserial`). The signing, store and bundle code (`alternet/site.py`) does not depend on the network layer.
- **Anyone can run a relay or a gate**, from the command line or the guided menu.
- **Browser access two ways:** the gate runs the client for you, or (experimental) the client runs
  [inside your browser](docs/018-browser-node.md).

## Limitations

- **One default relay today.** Unless told otherwise, everyone connects through Y-0-X's relay. If it is down, those
  who use only it cannot reach each other across the internet.
- Computers behind home routers need a relay; there is no hole punching.
- Site ids are 32 hex characters. Readable names are local or come from a directory you follow; there is no search.
- **A gate operator sees everything in its web terminal**, and serves other people's content from its own domain
  (scripts in sites are blocked). A browser-node visitor trusts the code the gate sends.
- Private sites are access-controlled, not encrypted at rest. The key file has no passphrase, and keys cannot be
  rotated or revoked.
- Relays are open to anyone who can reach them.
- It depends on Reticulum, whose licence is not a standard open-source licence (see "Licence note").

## What is unproven

- No independent security review, and no legal review, including of licence duties.
- It has not run at any scale: neither many nodes nor many relays. As far as the project's notes record, nobody else
  has run a public gate or relay yet.
- Use without internet beyond a local network (for example over radio) is planned, not built.
- The Linux package is untested; `browser-node/build-snapshot.sh` (building your own browser machine) has never been
  run; running app sites locally on Linux has not been tested; the server setup steps in the guides are untested.

## Install

**From source** (Python 3.9 or newer, git):

```sh
git clone https://github.com/jbiain/alternet.git
cd alternet
python3 -m venv .venv && . .venv/bin/activate
pip install --upgrade "pip>=23" "setuptools>=61"    # older pip (macOS's own Python has one) cannot do the next step
pip install -e .                                    # the `alternet` command, Reticulum (`rns`) and what it needs
alternet --version
```

You can also run it without installing the command: `python -m alternet ...`.

**Downloadable app:** no release has been published yet. You can build a macOS `.dmg` (unsigned, so macOS blocks it
until you allow it) or a Linux package yourself: [packaging/README.md](packaging/README.md).

**Start with the guided menu**, which says what each step does before doing it:

```sh
alternet setup
```

It covers browsing, publishing, running your node, opening apps, running a gate or a relay, adding the browser node,
and status.

## Join the network

```sh
alternet start      # creates ~/.alternet if needed, saves the default relay in your settings, opens the starting page
```

`alternet start --relay HOST:PORT` adds that relay instead of the default one. Run without `--relay`, `start` adds the
default each time. To leave the default out, see [Use a different relay](docs/019-join-the-network.md#4-use-a-different-relay).

## Try it in a browser

| Where | What runs where |
|---|---|
| [y-0-x.com](https://y-0-x.com/) | the gate runs the client; your browser is the screen. The operator can see your session |
| [y-0-x.com/lab](https://y-0-x.com/lab/) (experimental) | the client runs in your browser, on a Linux kernel compiled to WebAssembly; about 43 MB download |

In the browser node your keys are made on your device and the gate forwards encrypted traffic. You still trust the page
it sends; it sees when you connect and how much you send; an app's host sees what you do in that app; it works only
online, through that gate's relay; it needs a few hundred MB of memory; your identity is lost when you reload.

**The Linux kernel (unkernel) is not stored in this repository.** `alternet lab install` downloads it, with the other
files `/lab/` needs, onto a gate. Page source and build notes: [browser-node/](browser-node/).

## Quick start (one machine)

```
alternet init --no-auto                     # creates ~/.alternet with your owner key
alternet publish examples/sample-site --name alice
alternet sites                              # shows the 32-character site ID
alternet ls <id-prefix>                     # list pages
alternet read <id-prefix>                   # prints index.md (or the first page)
alternet read <id-prefix> about.txt
```

Publishing again with the same name makes version 2, 3, ... Use `--home DIR` (or `ALTERNET_HOME`) to
keep separate identities.

## Demo 1: everything on one machine (Proof 01 + Proof 03)

Runs three nodes and a fourth fresh reader, checks replication, update propagation, offline survival and
tamper rejection. About a minute.

```
python examples/three_nodes.py        # exit code 0 and "ALL STEPS PASSED" when it works
```

Steps it performs: A publishes and serves; B pins from A; C (connected only to B) reads; A publishes v2
and B updates itself; A is killed and a fresh node D still reads v2 from B; a corrupted bundle is rejected.

## Demo 2: two computers on one network

On computer A (the publisher):
```
alternet init --no-auto
alternet listen 4242
alternet publish examples/sample-site --name alice     # note the Site ID
alternet node                                          # leave running; allow the firewall prompt
```
On computer B (find A's address with `ipconfig getifaddr en0` on macOS or `hostname -I` on Linux):
```
alternet init --no-auto
alternet connect <A-address>:4242
alternet read <Site ID> --wait 20
```
B prints the page after verifying the signature and block hashes. To keep a replica, also run
`alternet pin <Site ID>` and `alternet node` on B. Stop A, and a third computer that connects to B can
still read the site.

On desktops you can drop `--no-auto` to try Reticulum's automatic LAN discovery (multicast), and skip
`connect`/`listen`. It does not work on iOS and may not work on networks that isolate clients.

## Demo 3: an iPhone (a-Shell)

Verified on 2026-11-04 with this `alternet` CLI (Mac + iPhone, same Wi-Fi: init, connect, read, sites, read --offline). The older spike also ran on the iPhone's hotspot. Install **a-Shell**
(free, App Store). Install Reticulum without dependencies (`--no-deps`). On the tested phone a-Shell already
provided `cryptography` (the tool reported `Crypto backend: cryptography`); if yours does not, the
pure-Python fallback is used automatically (tested on the Mac, not on a phone).
```
pip install --no-deps rns
# copy the core/ folder to the phone, for example:
#   on the Mac:   cd core && python3 -m http.server 8000     (same Wi-Fi)
#   in a-Shell:   curl -O http://<mac-address>:8000/core.tgz && tar xzf core.tgz
#   (create it first with: COPYFILE_DISABLE=1 tar --format ustar -czf core.tgz alternet examples)
python -m alternet init --no-auto --standalone
python -m alternet connect <mac-address>:4242
python -m alternet read <Site ID> --wait 20
```
Notes: a-Shell cannot write above `Documents`, so Alternet automatically stores its data in `~/Documents/.alternet` there (or pass `--home DIR`). Run commands one per line; a-Shell does not handle `&&`. Auto-discovery does not work on iOS, so use `connect` with the other device's address. To make the
phone a replica, run `python -m alternet pin <Site ID>` then `python -m alternet listen 4243` and
`python -m alternet node`, and keep a-Shell open in the foreground (iOS suspends it in the background).

## Demo 4: across the internet through a relay

Two devices on different networks (for example a home computer and a phone on mobile data) cannot
connect directly because home routers block incoming connections. Both connect OUT to a relay: a node
on a machine with a public address (a small cloud VPS works) that forwards traffic. The relay never needs
to be trusted with content: every block and manifest is verified by the reader.

The short guide is [docs/021-run-a-relay.md](docs/021-run-a-relay.md). Or set one up by hand (Ubuntu 24.04 example, as
root on the server; port 4242 is arbitrary, but a gate's browser node needs it):
```
apt-get install -y python3-venv
useradd --system --create-home --home-dir /var/lib/alternet --shell /usr/sbin/nologin alternet
python3 -m venv /opt/alternet/venv && /opt/alternet/venv/bin/pip install /path/to/core
runuser -u alternet -- env ALTERNET_HOME=/var/lib/alternet /opt/alternet/venv/bin/alternet init --no-auto --standalone --relay
runuser -u alternet -- env ALTERNET_HOME=/var/lib/alternet /opt/alternet/venv/bin/alternet listen 4242
# run `alternet node` under systemd (User=alternet, Environment=ALTERNET_HOME=/var/lib/alternet, Restart=always)
ufw allow 22/tcp && ufw allow 4242/tcp && ufw enable
```
Publisher (any network):
```
alternet connect RELAY_IP:4242
alternet publish examples/sample-site --name alice     # prints "Share as: SITEID@NODEADDRESS"
alternet node
```
Reader (any other network):
```
alternet connect RELAY_IP:4242
alternet read SITEID@NODEADDRESS --wait 60
```
Use the full `SITEID@NODEADDRESS` when you can: the address makes the reader ask the network for a path to the holder
(`alternet address` prints it), which works even through relays that rate-limit announcements. Without it, discovery relies on the holder's announcements (see Limits). Verified 2026-11-04: Mac publisher and an iPhone reader through a VPS relay.
Warning: there is no allowlist for relays, so anyone who finds the relay's address can connect to it.

## Demo 5: private sites (trusted peers)

By default a published site is public: anyone who can reach your node can read it. Publish with
`--private` and only peers you trust can fetch it. The flag is signed into the manifest, so replicas
honor it too.

```
# on the reader (B): find your peer id
alternet address                         # prints "node address" and "peer id"
# on the publisher (A): publish privately and trust B's peer id
alternet publish examples/private-site --name secret --private
alternet trust <B's peer id>             # takes effect immediately, no restart
alternet node
# on B
alternet read <site-id>@<A's node address>
```
Peers you did not trust get the same answer as "not found", even if they know the block hashes.
`alternet untrust <peer id>` revokes access; `alternet trusted` lists peers. Private sites are never
announced, so readers need the full `SITEID@NODEADDRESS`.
Verified by `python examples/private_site.py` (trusted peer reads, untrusted peer refused, direct block
requests refused, revocation works).

What this does NOT do: private content is **not encrypted at rest** and replicas hold it in plain text.
Trusting a peer lets that node read, copy and re-serve what it fetched, subject to its own settings.
Identity is per node (not per person), a trusted node's key theft gives access, and a reader reveals its
peer id to every holder it contacts. Treat it as access control between machines you choose, not as
confidentiality against a hostile host. The link itself is encrypted end to end, so a relay cannot read it.

## Demo 6: moving a site by USB stick (no network)

```
alternet export <Site ID> /Volumes/USB/alice.altbundle      # on computer A
alternet import /Volumes/USB/alice.altbundle                # on computer B
alternet read <Site ID> --offline
```
Import verifies the signature and every block first and stores nothing if anything is wrong.

## Demo 7: terminal apps and apps as sites

A site that contains an `app.json` is an app. Its files are signed like any site. `alternet run` runs it on your own
machine in an OS sandbox (bubblewrap on Linux, Seatbelt on macOS). Hosting apps for others (`app-serve`) needs
bubblewrap, so Linux; elsewhere it refuses unless you pass `--no-sandbox`, which runs them unconfined. The sandbox gives
a read-only system, a private `/tmp` and no network unless allowed. Design: `docs/014-apps-as-sites.md`;
security model: `docs/013-security.md`.

```
# host: one address that serves apps (each visitor gets their own sandboxed copy)
alternet app-serve --name hello --access public --cwd ~/hello-app -- python3 -u hello.py   # your program's folder
# visitor: open it from anywhere (Ctrl-] disconnects). Each app has its own address (shown at start);
# the host's menu address lists them all
alternet open ADDRESS                 # or SITE@ADDRESS, or a bare SITE id
# run an app site on your own machine, sandboxed
alternet run SITE
```
Visitors see what the app will do (runtime, network hosts, storage) and approve it before it runs. Secrets such
as an API key are typed by the visitor, held in memory only and never stored by the host. Per-app storage is
kept on the visitor's side (up to 8 MB). Terminal output is filtered so an app cannot use escape sequences to
read your clipboard or query your terminal.

A browser works too: a gate's home page is a terminal menu; pick an app or type an address, and the terminal runs in the
page. On someone else's gate the operator can see your session; run `alternet gateway` on your own computer for private
use, or try a browser node at `/lab/`.

## Demo 8: sharing connectivity and keeping storage in check

```
alternet relay                        # carry Alternet traffic for others (opens TCP port 4242; no internet sharing)
alternet relays [--add]               # list known relays (--add saves them all); `start` joins up to 3 of them
alternet gc --limit 500               # drop least-recently-used sites until under 500 MB
```
Pages can embed images (`![](logo.png)`) and simple forms (`:input`, `:check`, `:calc`); form values stay on
your machine. Sites you have read are cached, so they work offline (`sites` marks each as offline-ok or PARTIAL).

## Commands

| Command | Purpose |
|---|---|
| `setup` | guided numbered menu |
| `start [--relay HOST:PORT] [--site SITE@ADDR]` | set up if needed, join, open the starting page |
| `init [--no-auto] [--standalone] [--relay]` | create your home, owner key and settings |
| `bbs SITE` | browse a site as a menu |
| `name add NAME SITE[@ADDR]` / `list` / `rm` / `unpin` | local names for sites |
| `directory add SITE[@ADDR]` / `rm` / `list` | follow a shared list of names |
| `publish DIR --name NAME [--version N]` | pack and sign a site; version defaults to previous + 1 |
| `sites` / `ls SITE` | list local sites / list a site's pages |
| `read SITE [PATH] [--wait S] [--refresh] [--offline]` | print a page; fetch from the network if not stored |
| `pin SITE [--remove]` | keep a site replicated and updated while your node runs |
| `node [--interval S]` | run your node: announce and serve your sites, apply pins |
| `connect HOST:PORT` / `listen PORT` | add a peer / accept TCP connections |
| `config [--auto on/off] [--relay on/off] [--clear]` | show or change network settings |
| `export SITE FILE` / `import FILE` | `.altbundle` for USB/SD |
| `publish ... --private` / `--list` | serve only to trusted peers / ask gates and directories to list it |
| `trust PEERID` / `untrust PEERID` / `trusted` | manage who may read your private sites |
| `address` | show your node address and peer id |
| `id` | show your owner public key |
| `app-serve [--name N] [--access public\|trusted] [--cwd DIR] [--net] -- CMD...` | serve a sandboxed terminal app on its own address |
| `open ADDR[/APP]` / `SITE@ADDR` / `SITE` | connect to a hosted app |
| `run SITE` | run an app site locally in an OS sandbox |
| `relay [--port N] [--join HOST:PORT] [--no-mirror]` / `relays [--add]` | act as a relay / list known relays |
| `gateway [--port N] [--bind ADDR] [--relay-hint HOST:PORT]` | run a web gate |
| `lab install [--snapshot FILE] [--force]` / `lab status` | add the browser node to a gate |
| `feed`, `view`, `world`, `tour` | message rooms, show a picture, 3D view, demo (see `--help`) |
| `gc --limit MB` | evict least-recently-used sites |

Network changes take effect when you restart `alternet node`. Site arguments accept a unique ID prefix
for local sites; use the full 32 characters to fetch a new site.

## Files

Under `~/.alternet` (or `--home`): `owner.key` (your signing key, mode 0600; **back it up**, losing it means
you can no longer update your sites), `settings.json`, `pins.json`, `store/` (blocks and manifests),
`reticulum/` (generated config; do not edit, use `connect`, `listen`, `config`), `node.identity`, `names.json`.
Optional, for gates and app hosts: `site.json`, `webapps.json`, `apps.json`, `lab/`.

## Tests

```
python -m unittest tests.test_site          # fast: signing, tampering, bundles, path tricks, crypto interop
python -m unittest tests.test_network       # about 4 minutes: three_nodes.py, private_site.py, relay_discovery.py
```

## Limits and known issues (v0.1)

- **Access control is coarse.** Public sites are readable by anyone who can reach your node. Private sites are limited to trusted peers (Demo 5) but are not encrypted at rest.
- **NAT:** direct connections need a reachable address. Across networks use a relay (Demo 4); hole punching is future work.
- **Relays you do not control may stop forwarding your announcements.** Reticulum relays rate-limit announces per destination (default 1 per hour with 5 spare) and then block that node for about an hour. Alternet nodes announce politely (short burst at start, on changes, then every 30 s by default) and relays set up with `init --relay` relax the limit, but a stock Reticulum relay may still block you. `SITEID@NODEADDRESS` does not depend on announcements, so use it with third-party relays.
- **Names are local.** A site is identified by a 32-character hex ID; petnames, followed directories and 4-word aliases are conveniences (see `docs/017`). There is no search beyond what connected peers announce.
- **Reticulum version:** `rns` is held below 1.6.1, which broke fetching between nodes in our tests.
- A node announces at most 8 sites. Pins fetch updates only while `alternet node` runs.
- Old blocks are not garbage-collected after you publish a new version (`alternet gc` evicts whole sites by last use).
- **Apps:** hosting needs bubblewrap on Linux (Ubuntu 24.04 also needs an AppArmor `userns` profile); running an app site locally also works with macOS Seatbelt; Windows is refused. No per-session CPU/memory limits yet. Shared live state is limited to a per-app shared folder and signed feeds (`docs/015`).
- Several nodes on one machine: use `init --standalone` and different `--home` directories, as the demos do. In the default shared mode, two different homes on one machine confuse Reticulum's local instance.
- Phones: iOS has no auto-discovery and suspends apps in the background; treat phones as clients and occasional peers.
- Pure-Python Ed25519 (used when `cryptography` is missing) is slower and not hardened against timing attacks.
- The key file is not passphrase-protected; there is no key rotation or revocation yet.

## Web gate

`alternet gateway` serves Alternet to ordinary browsers: a terminal menu, plain pages for sites, on-demand fetching of
any public site, and optionally `/lab/`. Private sites are never listed or served. It listens on this computer only
unless you pass `--bind`:

```
alternet init --no-auto --standalone               # once
alternet connect RELAY_HOST:4242                   # without a relay it shows only what it already stores
alternet gateway --bind 0.0.0.0 --port 4280        # then open http://<this computer's LAN IP>:4280/
```

Read [docs/020-run-a-gate.md](docs/020-run-a-gate.md) before making one public: it covers `site.json`, apps, the browser
node, HTTPS, running it as a service, and what you become responsible for.

A gate also offers `curl -fsSL https://THE-GATE/install.sh | sh`, which installs the client from that gate. It runs a
script from that server, so use it only if you trust the operator.

## Licence note

Alternet's own code is licensed under **Apache-2.0** (see `LICENSE`). Reticulum is **not** part of this
repository and is not vendored: it is installed separately from PyPI (`pip install rns`) and is distributed
under its own "Reticulum License" (MIT plus a no-harm clause and a no-AI/ML-training clause, not
OSI-approved). By installing it you accept that licence. Alternet keeps its signing, storage and bundle code
independent of the carrier (`site.py`, `crypto.py`, `home.py`), so another carrier can replace it. See
`docs/006-licence-decision.md`.

The downloadable packages contain Reticulum and other software under their own licences
([packaging/README.md](packaging/README.md)). A gate serving `/lab/` distributes the Linux kernel and other GPL software
to its visitors ([browser-node/README.md](browser-node/README.md)). This is not legal advice.

## Petnames

Site ids are unreadable, so you can give them private local labels. They live in `names.json` in your home
and are never sent to anyone; the site id remains the identity.

```
alternet name add blog 3fa9c1...32hex...@NODEADDRESS
alternet name list
alternet read blog
alternet name rm blog
```
