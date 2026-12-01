# 019 - Join the network

To take part you need the `alternet` program and, to reach computers outside your own network, a **relay**: a computer
with a public address that passes Alternet traffic between others.

Out of the box the program offers one relay, `y-0-x.com:4242`, and one starting page. Both are run by the company
Y-0-X. They are defaults, not a requirement; see "Use a different relay". Whoever runs the relay you connect to can see
your IP address, when you connect and how much you send.

macOS and Linux only. Windows is not supported.

## 1. Install

### From source

Needs Python 3.9 or newer and git. On Debian or Ubuntu first run `sudo apt-get install git python3-venv`.

```sh
git clone https://github.com/jbiain/alternet.git
cd alternet
python3 -m venv .venv && . .venv/bin/activate
pip install --upgrade "pip>=23" "setuptools>=61"    # older pip (macOS's own Python has one) cannot do the next step
pip install -e .
alternet --version
```

In a new terminal, run `. .venv/bin/activate` in that folder again before using `alternet`.

### Downloadable app

**No release has been published yet**, so there is nothing to download. You can build the package yourself, on the kind
of system it is for:

```sh
python3 -m venv /tmp/alternet-build
/tmp/alternet-build/bin/pip install "rns>=1.5,<1.6.1" "pyinstaller==6.22.3"
/tmp/alternet-build/bin/python packaging/build.py
```

The result is in `packaging/dist/`. Details, installing and limits: [packaging/README.md](../packaging/README.md).

- macOS: a `.dmg` for the processor type of the build machine. The app is not signed or notarised by Apple: the first
  time, macOS refuses it, and you allow it under System Settings > Privacy & Security > Open Anyway. Do this only for a
  copy you built or trust. Opening the app shows the setup menu in a Terminal window.
- Linux: a `.tar.gz` (and a `.deb` where `dpkg-deb` exists). **The Linux build has not been tested.**

### From a gate's installer

A web gate offers `curl -fsSL https://THE-GATE/install.sh | sh`. This runs a script from that server and installs the
copy of the source that server sends, so use it only if you trust its operator. It installs with `pip install --user`,
which some systems refuse for their own Python (an "externally-managed-environment" error, for example on recent Debian
and Ubuntu); use the source install above there. After it, plain `alternet start` joins the default relay, not the
gate's.

## 2. The guided menu

```sh
alternet setup
```

A numbered menu. It says what each step will do and asks before it saves settings that open a port, or starts something
that keeps running. Ctrl-C goes back. It stores everything in `~/.alternet`
(`alternet --home FOLDER setup` for another place).

| Choice | What it does |
|---|---|
| 1. Browse the network | connects to the first relay in your settings, or to the default one if there is none, and opens the starting page; `q` quits |
| 2. Publish a folder as a site | signs the `.md`/`.txt` pages and other files in a folder |
| 3. Keep my node running | serves your sites while the window stays open |
| 4. Open an app by its address | uses a program running on someone else's computer; Ctrl-] disconnects |
| 5. Run a web gate | local web server only; see [020](020-run-a-gate.md) |
| 6. Run a relay | opens a TCP port; see [021](021-run-a-relay.md) |
| 7. Add the browser node to my web gate | downloads the files for `/lab/` |
| 8. Show status | your keys, sites and network settings |

Nothing is installed to start by itself.

## 3. Or by command

### One command

```sh
alternet start
```

It creates `~/.alternet` if there is none (LAN auto-discovery off), **saves the default relay in your settings**, names
the default starting page `home` if you have no `home` yet, and opens the text browser. Type a number to open an entry,
`b` to go back, `q` to quit. It also adds up to three relays listed by the default starting page once you have a copy of
it.

### Step by step

```sh
alternet init --no-auto --standalone
alternet connect y-0-x.com:4242
alternet read SITE@NODEADDRESS --wait 30          # one page
alternet bbs SITE@NODEADDRESS                     # browse it
```

`SITE@NODEADDRESS` is what a publisher gives you: two groups of 32 hex characters. The first identifies the site, the
second the computer that holds it. Every block and the signature are checked before anything is shown.

To give a site a short private name:

```sh
alternet name add alice SITE@NODEADDRESS
alternet read alice
```

### Publish

```sh
alternet publish examples/sample-site --name alice    # prints "Share as: SITE@NODEADDRESS"
alternet node                                         # leave running
```

Others can fetch your site only while a computer that holds it is running and reachable. To keep a copy of someone
else's site and pass it on: `alternet pin SITE@NODEADDRESS`, then `alternet node`. Private sites:
`publish --private` and `alternet trust PEERID` (README, Demo 5).

## 4. Use a different relay

You only see computers that your relay (or relays connected to it) can reach. Two unconnected relays are two separate
networks.

```sh
alternet init --no-auto --standalone                  # skip if you already have a home
alternet config --clear                               # removes ALL saved peers and listening ports
alternet connect relay.example.org:4242
alternet name add home SITE@NODEADDRESS               # a starting page on that network, if you know one
alternet bbs home
```

Take care with these:

- `alternet start` **without** `--relay` adds the default relay to your settings every time. Use
  `alternet start --relay relay.example.org:4242`, or `alternet bbs`.
- Even with `--relay`, `start` adds the relays listed in a stored copy of the default starting page. A home that has
  never fetched that page has none.
- Without your own `home` name, `start` and menu choice 1 look for the default starting page.
- In the menu, choice 1 uses the default relay when your settings list none; it names it before connecting but does
  not offer another. Save yours first, with `alternet connect` or in choice 3 or 4: answer `n` to "Join the public
  relay?" and type it. If your settings already list a relay, the menu keeps it.
- Check what is saved with `alternet config`.

## 5. Look after your key

`owner.key` in your home folder is what lets you update your sites. Back it up and never share it. It is not protected
by a passphrase and cannot be revoked or replaced.

## What was tested

On macOS (2026-12-01), from a copy of the source, against a relay on the same computer: the source install, `init`,
`config --clear`, `connect`, `publish`, `node`, `read`, `name`, `bbs`, `start --relay`, the menu (publish, status, the
relay questions), and a local gate's `install.sh` with the macOS system Python. Not tested for this guide: `git clone`
itself, the default relay and starting page, `pin`, building or opening the app, and anything on Linux.
