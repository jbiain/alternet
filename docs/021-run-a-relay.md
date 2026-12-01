# 021 - Run a relay

A relay is an Alternet node on a computer that others can reach. They connect to it, and it passes Alternet traffic
between them. It does not share your internet connection and gives no access to your local network.

## What you take on

- **It is open to anyone** who can reach the port. There is no list of allowed users, and Alternet sets no bandwidth
  limit. Watch your traffic and your provider's terms.
- Links between nodes are encrypted end to end, so the relay cannot read what they exchange. It does see IP addresses,
  timing, volume, and the public announcements that nodes broadcast (their addresses and the ids and versions of the
  public sites they hold).
- Laws about carrying other people's traffic depend on where you are. This is not legal advice.

## Try it on your own computer

Install from source first ([019](019-join-the-network.md), "From source").

```sh
alternet --home ~/alternet-relay init --no-auto --standalone
alternet --home ~/alternet-relay relay --port 4242 --no-mirror
```

Leave it running; Ctrl-C stops it. It prints its node address. From another terminal (activate the virtual environment
there too):

```sh
alternet --home ~/alternet-a init --no-auto --standalone
alternet --home ~/alternet-a connect 127.0.0.1:4242
alternet --home ~/alternet-a publish examples/sample-site --name alice     # note "Share as: SITE@NODEADDRESS"
alternet --home ~/alternet-a node
```

And from a third:

```sh
alternet --home ~/alternet-b init --no-auto --standalone
alternet --home ~/alternet-b connect 127.0.0.1:4242
alternet --home ~/alternet-b read SITE@NODEADDRESS --wait 30
```

The third terminal prints the page that the second one published. On other computers replace `127.0.0.1` with the
relay's public address.

## Options

| Option | Effect |
|---|---|
| `--port N` | TCP port to accept connections on (default 4242). A gate's browser node needs 4242 on the gate's machine |
| `--join HOST:PORT` | also connect to another relay, so both networks reach each other |
| `--no-mirror` | do not keep a copy of the default starting page. Without this option the page is pinned (saved in your settings; `alternet --home ~/alternet-relay pin SITE --remove` undoes it) |

`relay` **saves** its settings in that home: relaying on, the listening port, and any `--join`. Later `node` or
`gateway` runs from the same home relay and open the port too, so give the relay its own home. To undo:

```sh
alternet --home ~/alternet-relay config --relay off --clear
```

It listens on all IPv4 interfaces. Allow the TCP port in the machine's firewall, and forward it on your router if the
machine is at home.

## As a service on a Linux server

**Not tested** (written on macOS). Ubuntu or Debian, as root:

```sh
apt-get install -y git python3-venv
useradd --system --create-home --home-dir /var/lib/alternet --shell /usr/sbin/nologin alternet
git clone https://github.com/jbiain/alternet.git /opt/alternet/src
python3 -m venv /opt/alternet/venv
/opt/alternet/venv/bin/pip install --upgrade "pip>=23" "setuptools>=61"
/opt/alternet/venv/bin/pip install -e /opt/alternet/src
runuser -u alternet -- /opt/alternet/venv/bin/alternet --home /var/lib/alternet/relay init --no-auto --standalone
```

`/etc/systemd/system/alternet-relay.service` (the limits are starting points; adjust them to your machine):

```ini
[Unit]
Description=Alternet relay
After=network-online.target
Wants=network-online.target

[Service]
User=alternet
ExecStart=/opt/alternet/venv/bin/alternet --home /var/lib/alternet/relay relay --port 4242 --no-mirror
Restart=always
RestartSec=10
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
ReadWritePaths=/var/lib/alternet/relay
MemoryMax=300M
CPUQuota=50%
TasksMax=64

[Install]
WantedBy=multi-user.target
```

```sh
systemctl daemon-reload && systemctl enable --now alternet-relay
journalctl -u alternet-relay -f
ufw allow 4242/tcp        # if you use ufw; allow your SSH port too before enabling it
```

To update: `git -C /opt/alternet/src pull`, then `systemctl restart alternet-relay`.

## The network's dependence on one default relay

Today the program points everyone at one relay unless told otherwise:

| Where | What it uses |
|---|---|
| `alternet start` | `y-0-x.com:4242` unless `--relay` is given, and relays listed in the default starting page's `relays.txt` |
| `alternet setup` | offers the same relay (you can refuse and type another) |
| the starting page | one site held by one node, set in `alternet/cli.py` (`LANDING_SITE`) |

If that relay is down, people who only use it cannot reach each other across the internet. Direct and local network
connections, and files moved with `export`/`import`, still work. Running more relays only helps people who connect to
them, or whose relay is joined to them with `--join`. Behaviour with many relays and many users has not been measured.

How others use your relay:

```sh
alternet connect your.host:4242                      # add it (see 019 for removing the default one)
alternet start --relay your.host:4242                # or pass it on every start
```

A web gate advertises it with `gateway --relay-hint your.host:4242` ([020](020-run-a-gate.md)). A fork that wants
different defaults changes `LANDING_RELAY` and `LANDING_SITE` in `alternet/cli.py`.

If you connect your relay to third-party Reticulum relays, they may stop forwarding announcements from busy nodes.
Sharing sites as `SITE@NODEADDRESS` does not depend on announcements.

## What was tested

On macOS (2026-12-01), on one computer: the three-terminal example above and the undo command. The test copy was
changed to listen on `127.0.0.1` only. Not tested: the service, firewall, router and Linux steps, and `--join`
between two machines.
