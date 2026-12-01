# 020 - Run a gate

A gate lets people use Alternet from an ordinary web browser. It is one program, `alternet gateway`, plus a few
optional files in its home folder. Anyone can run one; it asks nobody's permission and describes only its operator.

| Page | What it is | Needs |
|---|---|---|
| `/` | a terminal menu in the browser | JavaScript |
| `/bbs`, `/directory`, `/s/SITE/` | sites as plain web pages | nothing |
| `/terminal/ws` | the terminal behind the menu: the gate runs `alternet open` for the visitor | a relay |
| `/lab/` (optional) | the client runs in the visitor's browser | `alternet lab install` and a relay on the gate's machine, port 4242 |
| `/install.sh`, `/core.tgz` | the gate hands out the client's source | an editable install from source (below) |

## Before you start: your risks

- **You can see web sessions.** In the web terminal everything a visitor types and sees, including passwords or API
  keys typed into an app, passes in clear through your machine. Tell your visitors.
- **You serve other people's content.** Any visitor can ask your gate to fetch any public site. The gate **stores it,
  serves it from your domain, and offers it to other nodes** while it runs. You may be legally responsible for what you
  serve and host. There is no block list and no command to remove one site.
- **Site content is untrusted.** The gate tells browsers not to run scripts in any page or file of a site, and
  sandboxes files such as HTML or SVG. This relies on the browser, so keep a gate on a domain (or subdomain) of its
  own, without logins or cookies of value. A site can still show misleading text, forms or links under your name.
- **Serving `/lab/` and the source makes you a distributor** (see "Licences").
- The gateway keeps no access log, has no accounts and no per-visitor request limit. It speaks plain HTTP only.

Nothing here has had a security or legal review.

## 1. Try it on one computer

Install from source ([019](019-join-the-network.md), "From source"). Use `pip install -e .` as written there: a plain
`pip install .` produces a `/core.tgz` without `pyproject.toml`, so the gate's installer does not work.

Use one terminal for each program that stays running, and activate the virtual environment in each. Run them from the
source folder.

**Terminal 1, a relay** (details: [021](021-run-a-relay.md)):

```sh
alternet --home ~/alternet-relay init --no-auto --standalone
alternet --home ~/alternet-relay relay --port 4242 --no-mirror
```

**Terminal 2, the gate's setup.** The gate gets its own home, separate from the relay's:

```sh
alternet --home ~/alternet-gate init --no-auto --standalone
alternet --home ~/alternet-gate connect 127.0.0.1:4242
```

Start it:

```sh
alternet --home ~/alternet-gate gateway --port 4280 --relay-hint 127.0.0.1:4242
```

Open `http://127.0.0.1:4280/`. It listens on this computer only (add `--bind 0.0.0.0` to open it to your local
network). Ctrl-C stops it.

`--relay-hint` is the relay address the gate gives to others: it is printed in `/install.sh`, **and the web terminal
sessions connect through it**. On a public server give the relay's public address, for example
`--relay-hint gate.example.org:4242`. Without the option the first address in the gate's `connect` setting is used;
if that is `127.0.0.1`, `/install.sh` prints an address that is useless to visitors.

Check it from another terminal:

```sh
curl -s http://127.0.0.1:4280/about
curl -s http://127.0.0.1:4280/install.sh | grep "alternet connect"
curl -s http://127.0.0.1:4280/core.tgz | tar tz | grep pyproject.toml
```

## 2. Say who runs it: `site.json`

Optional file `site.json` in the gate's home. Without it the gate is called "Alternet" and shows no company, contact or
legal text. All keys are optional.

```sh
cat > ~/alternet-gate/site.json <<'EOF'
{
  "name": "Example Gate",
  "tagline": "A gate to Alternet run by volunteers.",
  "about": ["We run this gate for our club.", "Web sessions are visible to us. Do not type secrets."],
  "contact": "admin@example.org",
  "legal": ["Operator: Example Club"]
}
EOF
```

The file is read on each request, no restart needed. A key with a wrong type or too long a value is ignored; if the
file is not valid JSON the whole file is ignored, with no error message. Check with
`curl -s http://127.0.0.1:4280/about`.

| Keys | Type |
|---|---|
| `name` (60), `tagline` (160), `splash` (40), `intro` (300) | text, with maximum length |
| `about` (up to 20 paragraphs), `legal` (up to 10 lines) | list of text |
| `contact` | one email address |
| `hardware` | list of paragraphs; adds a hardware page |
| `about_blurb`, `about_link`, `about_description`, `hardware_blurb`, `hardware_description`, `software_blurb`, `software_text`, `software_description` | menu and page descriptions |

The full list with meanings is at the top of [alternet/siteconf.py](../alternet/siteconf.py). Links to the project's
GitHub page are built into the pages.

## 3. Sites and names

The gate shows the sites it stores and fetches others when asked: `/s/SITE@NODEADDRESS/`. To publish your own page on
it (restart the gateway afterwards so it announces it):

```sh
alternet --home ~/alternet-gate publish examples/sample-site --name welcome --list
```

`--list` includes it in `/sitemap.xml`. `/directory` lists `--list` sites announced by **other** nodes once the gate
holds a copy of them.

Readable names are optional. They live in the gate's `names.json`, which you edit with:

```sh
alternet --home ~/alternet-gate name add welcome SITE
```

Then `http://127.0.0.1:4280/s/welcome/` works. These are your names for your gate, not names on the network.

Fetched sites stay on disk. Limit them from time to time (your own and pinned sites are kept):

```sh
alternet --home ~/alternet-gate gc --limit 500
```

## 4. Apps in the menu: `webapps.json`

An app runs on an **app host**, which can be any computer connected to the same network. The gate only lists its
address.

Make a small app, then host it in a third terminal. Hosting needs the `bubblewrap` sandbox, which is Linux only.

```sh
mkdir -p ~/hello-app
cat > ~/hello-app/hello.py <<'EOF'
name = input("Your name: ")
print("Hello,", name)
input("Press Enter to close. ")
EOF
alternet --home ~/alternet-apps init --no-auto --standalone
alternet --home ~/alternet-apps connect 127.0.0.1:4242
alternet --home ~/alternet-apps app-serve --name hello --access public --cwd ~/hello-app -- python3 -u hello.py
```

On macOS this last command refuses to start. To try it there anyway, add `--no-sandbox` before `--`: the app then runs
**unconfined**, so do that only with code you wrote, never on a public gate.

It prints a line with the app's name and its 32-character address (use that one, not the "Menu address"). List it on
the gate, replacing `APPADDRESS`:

```sh
cat > ~/alternet-gate/webapps.json <<'EOF'
[
  {"name": "hello", "address": "APPADDRESS", "desc": "says hello"}
]
EOF
```

Reload `/`, choose "software", then "hello". `http://127.0.0.1:4280/?open=hello` opens it directly. The list is read on
each request; an entry with a malformed address is skipped. (`apps.json`, a different file in the app host's home,
configures several apps for `app-serve`; see [013](013-security.md).)

Run a public app host as its own user, ideally on its own machine: strangers are running a program on it.

Web terminal limits, built in: 4 sessions at once, 1 hour each, closed after 15 minutes without typing.

## 5. The browser node at `/lab/` (optional)

```sh
alternet --home ~/alternet-gate lab install
alternet --home ~/alternet-gate lab status
```

This downloads third-party files into `<gate home>/lab/` (about 62 MB on disk), accepts each only if it matches a hash
in [alternet/labsetup.py](../alternet/labsetup.py), and runs none of them. The gateway serves the folder at once, no
restart needed. Open `http://127.0.0.1:4280/lab/` and press Start; its menu shows the apps from `webapps.json`. A
visitor downloads about 43 MB.

| File | Downloaded from |
|---|---|
| unkernel (includes the Linux kernel) | the npm registry |
| `alpine.erofs` | the unkernel release on GitHub, or `y-0-x.com` if that fails |
| `vm.snap.gz`, the saved machine | **`y-0-x.com` only** |

The Linux kernel and the other binaries are **not stored in the Alternet repository**.

**You depend on y-0-x.com for the saved machine.** If it is unreachable, or its file is replaced, the install fails
until the hash in `labsetup.py` is updated. The alternative is to build your own with
`browser-node/build-snapshot.sh` and pass `--snapshot vm.snap.gz`; **that script has never been run**. The published
saved machine contains the Alternet client as it was when it was built, which may differ from your gate's version.

The page's only network route is the gate's pipe to `127.0.0.1:4242`, so a relay must run on the same machine, and
apps must be reachable through it. (The address `178.128.165.25:4242` in the page's source is only a label: nothing is
sent to it. See [browser-node/README.md](../browser-node/README.md).)

Limits, built in: 6 pipes at once, 2 per visitor, each at most 1 hour and 20 MB, closed after 15 idle minutes.

Here the visitor's keys are made in their browser and the gate forwards encrypted traffic. The gate still sends the
code they run, sees their address, timing and volume, and if you also host the app, sees what they do in it.

Replace the folder, for example after updating Alternet, with `lab install --force`. Remove the feature by deleting
`<gate home>/lab`.

## 6. Public server with HTTPS

**Everything in this section is untested** (no Linux, systemd or Caddy was available). You need a server, a domain
pointing at it, and ports 80, 443 and 4242 open.

As root on Ubuntu or Debian, first do the install and relay service in [021](021-run-a-relay.md), "As a service on a
Linux server". Then:

```sh
G="runuser -u alternet -- /opt/alternet/venv/bin/alternet --home /var/lib/alternet/gate"
$G init --no-auto --standalone
$G connect 127.0.0.1:4242
$G lab install            # optional
```

Put `site.json` and `webapps.json` in `/var/lib/alternet/gate/`, readable by the user `alternet`.

`/etc/systemd/system/alternet-gate.service` (change `gate.example.org`; the limits are starting points):

```ini
[Unit]
Description=Alternet web gate
After=network-online.target alternet-relay.service
Wants=network-online.target

[Service]
User=alternet
ExecStart=/opt/alternet/venv/bin/alternet --home /var/lib/alternet/gate gateway --bind 127.0.0.1 --port 4280 --relay-hint gate.example.org:4242
Restart=always
RestartSec=10
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
ReadWritePaths=/var/lib/alternet/gate
MemoryMax=600M
CPUQuota=80%
TasksMax=128

[Install]
WantedBy=multi-user.target
```

```sh
systemctl daemon-reload && systemctl enable --now alternet-gate
```

The reverse proxy adds HTTPS. With [Caddy](https://caddyserver.com/), `/etc/caddy/Caddyfile`:

```
gate.example.org {
    reverse_proxy 127.0.0.1:4280
}
```

Then `systemctl reload caddy`. Any other proxy must pass WebSocket upgrades, keep the `Host` header (both terminals
refuse other origins), set `X-Forwarded-Proto`, and append the client's address as the last `X-Forwarded-For` entry
(the `/lab/` per-visitor limit uses it). Keep the gateway bound to `127.0.0.1`: anyone who reaches it directly can fake
that header.

Check `https://gate.example.org/`, open an app, and open `/lab/`. Consider disk limits and a timer for
`gc --limit`. To update: `git -C /opt/alternet/src pull`, `$G lab install --force`, and restart both services.

## Licences

Not legal advice; none of this has been reviewed.

- Alternet is Apache-2.0. `/core.tgz` hands visitors its source with its `LICENSE`, including xterm.js (MIT).
- Reticulum uses the **Reticulum License**, which is not a standard open-source licence: it forbids use in systems built
  to harm people and use for AI training data, and its notice must travel with copies. You accept it by installing
  Reticulum.
- `/lab/` sends every visitor the Linux kernel and BusyBox (**GPL-2.0**), unkernel (GPL-2.0-or-later and MIT), Alpine
  Linux packages (various licences, several GPL), Python, `cryptography`, Reticulum, xterm.js and Alternet. **Serving
  them makes you their distributor**, with each licence's duties, including GPL-2.0's duty to provide the corresponding
  source. A link to someone else's repository may not be enough. Y-0-X hosts the source of what it serves and a written
  offer at <https://y-0-x.com/lab/source/>; you need your own copy of the files and notice for your gate (template:
  [browser-node/NOTICES-template.md](../browser-node/NOTICES-template.md); duties: [022](022-licence-duties.md)). See
  also [browser-node/README.md](../browser-node/README.md).

## What was tested

On macOS (2026-12-01), sections 1 to 5, from a copy of the source with fresh homes, everything on `127.0.0.1` (the test
copy's relay was changed to listen there only): the gate pages with `curl` and headless Chrome, `/install.sh` with the
macOS system Python, `site.json`, names, `/directory`, `gc`, an app (with `--no-sandbox`) through the web terminal, a
real `lab install`, and the lab page starting and opening that app.

Not tested: Linux, the bubblewrap sandbox, section 6, `--bind 0.0.0.0`, a public domain, `/lab/` from another computer
or a phone, and `build-snapshot.sh`.
