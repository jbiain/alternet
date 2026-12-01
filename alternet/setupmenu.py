"""`alternet setup`: a guided, numbered text menu. It is also what the packaged app opens.

Standard library only. Rules it follows: say what a step will do before doing it; ask before changing settings,
opening a port or starting anything that keeps running; never replace existing keys or settings behind your
back; install nothing on the system. Long-running steps run as a child copy of this program (see selfcmd), so
Ctrl-C stops that step and brings you back here."""
import os, re, shlex, signal, socket, subprocess, sys
from . import site as sitelib
from .selfcmd import self_command

HEX32 = re.compile(r"[0-9a-f]{32}\Z")
APP_ADDRESS = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.@/-]{0,127}\Z")     # an address or a name; never starts with "-"
SITE_NAME = re.compile(r"[a-z0-9][a-z0-9._-]{0,31}\Z")
HOSTPORT = re.compile(r"[A-Za-z0-9.-]+:\d{1,5}\Z")
GATEWAY_PORT, RELAY_PORT = 4280, 4242
MAX_FOLDER_FILES = 2000

TITLE = "Alternet - what do you want to do?"
CHOICES = (
    ("Browse the network", "browse"),
    ("Publish a folder as a site", "publish"),
    ("Keep my node running (so others can reach my sites)", "node"),
    ("Open an app by its address", "open_app"),
    ("Run a web gate (use Alternet from a web browser)", "gateway"),
    ("Run a relay (help carry the network)", "relay"),
    ("Add the browser node to my web gate", "lab"),
    ("Show status", "status"),
)


class Back(Exception):
    """Leave the current step and show the main menu again."""


def run_child(argv):
    """Run a step as a child process and wait for it. Ctrl-C reaches the child too; we wait for it to finish
    and force it only if it does not stop. Returns the exit code."""
    p = subprocess.Popen(argv)
    interrupted = 0
    while True:
        try:
            return p.wait(timeout=10 if interrupted else None)
        except KeyboardInterrupt:
            interrupted += 1
            if interrupted > 1:
                p.terminate()
        except subprocess.TimeoutExpired:
            p.kill()


def port_free(port, bind):
    """True if a TCP server could listen on bind:port right now."""
    s = socket.socket()
    try:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((bind, port))
        s.listen(1)
        return True
    except OSError:
        return False
    finally:
        s.close()


def clean_path(text):
    """A folder as typed or dragged into a terminal: quotes or backslash-escaped spaces are undone."""
    text = text.strip()
    if len(text) > 1 and text[0] == text[-1] and text[0] in "\"'":
        text = text[1:-1]
    elif "\\" in text:
        try:
            parts = shlex.split(text)
        except ValueError:
            parts = []
        if len(parts) == 1:
            text = parts[0]
    return os.path.abspath(os.path.expanduser(text)) if text else ""


def scan_folder(folder, home_path):
    """(file count, total bytes) of what publishing `folder` would include. Raises ValueError with a plain
    reason when publishing it would be a mistake."""
    real, home = os.path.realpath(folder), os.path.realpath(home_path)
    if not os.path.isdir(real):
        raise ValueError("that is not a folder")
    inside = lambda a, b: a == b or a.startswith(b.rstrip(os.sep) + os.sep)
    if inside(home, real) or inside(real, home):
        raise ValueError("that folder holds (or is inside) your Alternet home, which contains your private keys")
    if inside(os.path.realpath(os.path.expanduser("~")), real):
        raise ValueError("that is your whole home folder (or contains it). Make a new folder with only the pages "
                         "you want to share")
    count = size = 0
    for root, dirs, files in os.walk(real):
        dirs[:] = [d for d in dirs if not d.startswith(".")]      # not published (see site.pack)
        for f in files:
            if f.startswith("."):
                continue
            n = os.path.getsize(os.path.join(root, f))
            if n > sitelib.MAX_FILE:
                raise ValueError("%s is larger than the %d MB limit per file" % (f, sitelib.MAX_FILE >> 20))
            if f.endswith((".key", ".identity", ".pem")):
                raise ValueError("%s looks like a private key; remove it from the folder first" % f)
            count, size = count + 1, size + n
            if count > MAX_FOLDER_FILES:
                raise ValueError("it has more than %d files; choose a smaller folder" % MAX_FOLDER_FILES)
    if not count:
        raise ValueError("there are no files to publish in it")
    return count, size


class Menu:
    def __init__(self, home, ask=input, say=print, run=run_child, free=port_free):
        self.home, self._ask, self.say, self._run, self.free = home, ask, say, run, free

    # ------------------------------------------------------------- asking
    def ask(self, question, default=None):
        text = self._ask("%s%s: " % (question, " [%s]" % default if default not in (None, "") else "")).strip()
        return text or ("" if default is None else str(default))

    def confirm(self, question, default=False):
        while True:
            text = self._ask("%s [%s] " % (question, "Y/n" if default else "y/N")).strip().lower()
            if not text:
                return default
            if text in ("y", "yes"):
                return True
            if text in ("n", "no"):
                return False
            self.say("Please answer y or n.")

    def require_yes(self, question, default=False):
        if not self.confirm(question, default):
            self.say("Nothing was started or changed by that step.")
            raise Back

    def ask_port(self, question, default):
        while True:
            text = self.ask(question, default)
            if text.isdigit() and 1024 <= int(text) <= 65535:
                return int(text)
            self.say("Give a number from 1024 to 65535.")

    def alternet(self, *args):
        """Run an alternet command on this home; returns its exit code."""
        return self._run(self_command("--home", self.home.path, *args))

    def command_line(self, *args):
        argv = self_command(*args)
        if self.home.path != type(self.home)(None).path:
            argv = self_command("--home", self.home.path, *args)
        return " ".join(shlex.quote(a) for a in argv)

    # ------------------------------------------------------------- shared steps
    def ensure_home(self):
        if self.home.exists():
            return
        self.say("\nFirst, Alternet needs a folder for your settings and keys:\n  %s" % self.home.path)
        self.say("Existing keys there are kept. LAN auto-discovery starts switched off.")
        self.require_yes("Create it now?", True)
        self.home.init(auto=False, standalone=True)
        self.say("Created. The file owner.key in that folder is what proves your sites are yours: back it up "
                 "and never share it.")

    def ensure_relay(self):
        """Offer to join the public relay if no peer is configured. Never changes an existing list."""
        from .cli import LANDING_RELAY
        s = self.home.settings()
        if s["connect"]:
            self.say("Your settings already connect to: %s" % ", ".join(s["connect"]))
            return
        self.say("\nYou are not connected to any other computer yet. A relay passes Alternet traffic between "
                 "computers. The public one is %s.\nJoining makes an outgoing connection only; it opens nothing on "
                 "your computer. It is saved in your settings." % LANDING_RELAY)
        if self.confirm("Join the public relay?", True):
            s["connect"].append(LANDING_RELAY)
            self.home.save_settings(s)
            return
        other = self.ask("Another relay as HOST:PORT (Enter for none)")
        if other:
            if HOSTPORT.match(other):
                s["connect"].append(other)
                self.home.save_settings(s)
            else:
                self.say("That is not HOST:PORT, so no relay was added.")

    def describe_network(self, extra_listen=()):
        """Say what a long-running step will do on the network, from the saved settings."""
        s = self.home.settings()
        self.say("  connects out to:      %s" % (", ".join(s["connect"]) or "nobody"))
        self.say("  finds LAN computers:  %s" % ("yes" if s["auto"] else "no"))
        ports = sorted(set(s["listen"]) | set(extra_listen))
        self.say("  accepts connections:  %s" % (", ".join("TCP port %d (from any computer that can reach you)" % p
                                                        for p in ports) or "no port is opened"))
        if s["relay"]:
            self.say("  carries other computers' Alternet traffic: yes (relay setting is on)")

    def check_listen_ports(self):
        busy = [p for p in self.home.settings()["listen"] if not self.free(p, "0.0.0.0")]
        if busy:
            self.say("\nTCP port %s from your settings is already in use, probably by a relay or node you already "
                     "have running from this home. Stop it first, or use a separate home for this:\n  %s"
                     % (", ".join(map(str, busy)),
                        " ".join(shlex.quote(a) for a in self_command("--home", self.home.path + "-2", "setup"))))
            raise Back

    def start_long(self, *args):
        self.say("\nStarting. Press Ctrl-C to stop it and come back to this menu. It also stops if you close "
                 "this window.\n")
        code = self.alternet(*args)
        if code not in (0, 130, -signal.SIGINT):
            self.say("\nIt stopped with an error (code %s). The message above says why." % code)
        else:
            self.say("\nStopped.")

    # ------------------------------------------------------------- the choices
    def browse(self):
        from .cli import LANDING_RELAY
        self.say("\nBrowse the network: opens the starting page in this window. Press q to come back.")
        self.ensure_home()
        connect = self.home.settings()["connect"]
        relay = connect[0] if connect else LANDING_RELAY
        self.say("It connects out to the relay %s (no port is opened on your computer). It saves that relay, and any "
                 "further relays the starting page lists, in your settings, and keeps a copy of the pages you read." % relay)
        if self.home.settings()["listen"]:
            self.say("Your settings also accept connections:")
            self.describe_network()
        self.require_yes("Connect and browse?", True)
        self.alternet("start", "--relay", relay)

    def publish(self):
        self.say("\nPublish a folder: its .md or .txt pages (and every other file in it) become a site signed with "
                 "your key. index.md is the front page.")
        self.ensure_home()
        while True:
            folder = clean_path(self.ask("Folder to publish (you can drag it here; Enter to go back)"))
            if not folder:
                raise Back
            try:
                count, size = scan_folder(folder, self.home.path)
                break
            except (ValueError, OSError) as e:
                self.say("Cannot publish it: %s." % e)
        key = self.home.key()
        default = re.sub(r"[^a-z0-9._-]+", "-", os.path.basename(folder).lower()).strip("-._")[:32] or "site"
        while True:
            name = self.ask("Name of the site", default)
            old = self.home.store().info(sitelib.site_id(key.public_bytes(), name))
            if old or SITE_NAME.match(name):
                break
            self.say("Use 1-32 characters from a-z 0-9 . _ -")
        if old:
            self.say("You already published %r (version %d). This publishes version %d, which replaces it for "
                     "readers. The name and site id stay the same." % (name, old["version"], old["version"] + 1))
        was_private = bool(old) and old.get("access") == "private"
        was_listed = bool(old) and bool(old.get("listed"))
        private = self.confirm("Private (only computers you mark as trusted can read it)?", was_private)
        listed = False if private else self.confirm(
            "Ask public directories to list it, so strangers can find it?", was_listed)
        self.say("\nAbout to publish %d file(s), %.1f KB, from %s\n  name: %s\n  readers: %s\n  listed: %s"
                 % (count, size / 1024, folder, name,
                    "trusted computers only" if private else "anyone who has the address", "yes" if listed else "no"))
        self.require_yes("Publish it?")
        args = ["publish", folder, "--name", name] + (["--private"] if private else []) + (["--list"] if listed else [])
        if self.alternet(*args) != 0:
            self.say("Publishing failed. The message above says why.")
            return
        self.say("\nPublished and stored on this computer. Others can reach it only while your node is running.")
        if self.confirm("Set up and start your node now?"):
            self.node()

    def node(self):
        self.say("\nKeep my node running: serves your public sites to others and keeps pinned sites up to date.")
        self.ensure_home()
        self.ensure_relay()
        self.check_listen_ports()
        self.say("\nWhile it runs, it:")
        self.describe_network()
        self.say("To start it again later without this menu:\n  %s\nNothing is installed to run it automatically. "
                 "To have it start when you log in, add that command to your system's login items (macOS) or a "
                 "systemd user service (Linux) yourself." % self.command_line("node"))
        self.require_yes("Start the node now?")
        self.start_long("node")

    def open_app(self):
        self.say("\nOpen an app: connects this window to a program running on someone else's computer. What you type "
                 "is sent to that computer. Press Ctrl-] to disconnect.")
        self.ensure_home()
        self.ensure_relay()
        while True:
            address = self.ask("App address, as given by its host (Enter to go back)")
            if not address:
                raise Back
            if APP_ADDRESS.match(address):
                break
            self.say("An address is 32 letters and digits, optionally followed by /NAME. A saved name works too.")
        if self.home.settings()["listen"]:
            self.check_listen_ports()
            self.describe_network()
        self.require_yes("Connect to %s?" % address, True)
        if self.alternet("open", address) not in (0, 130, -signal.SIGINT):
            self.say("Could not use that app. The message above says why.")

    def gateway(self):
        self.say("\nRun a web gate: a small web server on this computer that shows Alternet in a web browser, "
                 "including a terminal for apps.\n"
                 "  - Only this computer can open it. Others cannot until you put it behind an HTTPS web server "
                 "(a reverse proxy such as Caddy or nginx).\n"
                 "  - As the operator you can see everything typed and shown in web sessions. Tell your visitors.\n"
                 "  - Visitors can ask it to fetch any public site.")
        self.ensure_home()
        self.ensure_relay()
        self.check_listen_ports()
        while True:
            port = self.ask_port("Web port on this computer", GATEWAY_PORT)
            if self.free(port, "127.0.0.1"):
                break
            self.say("Port %d is already in use. Choose another." % port)
        self.say("\nWhile it runs, it:\n  serves web pages at:  http://127.0.0.1:%d/ (this computer only)" % port)
        self.describe_network()
        self.require_yes("Start the web gate now?")
        self.say("Then open http://127.0.0.1:%d/ in your web browser." % port)
        self.start_long("gateway", "--bind", "127.0.0.1", "--port", str(port))

    def relay(self):
        from .cli import LANDING_RELAY
        self.say("\nRun a relay: other people connect to this computer and it passes Alternet traffic between them. "
                 "It shares no internet access and nothing else on your network.\n"
                 "  - It opens a TCP port to every computer that can reach you.\n"
                 "  - To be reachable from the internet you must forward that port on your router or firewall.\n"
                 "  - It changes your settings and they stay changed: later node or gate runs from this home also "
                 "relay and open that port. Undo with: %s" % self.command_line("config", "--relay", "off", "--clear"))
        self.ensure_home()
        port = self.ask_port("TCP port to accept connections on", RELAY_PORT)
        if not self.free(port, "0.0.0.0"):
            self.say("Port %d is already in use (maybe a relay is already running)." % port)
            raise Back
        self.check_listen_ports()
        settings = self.home.settings()
        join = None
        if settings["connect"]:
            self.say("It will also connect to the relays already in your settings: %s" % ", ".join(settings["connect"]))
        elif self.confirm("Also connect it to the public relay %s, so both networks reach each other?" % LANDING_RELAY, True):
            join = LANDING_RELAY
        mirror = self.confirm("Keep a copy of the public starting page, so it stays available?", True)
        preview = dict(settings, connect=settings["connect"] + ([join] if join else []))
        self.say("\nWhile it runs, it:\n  connects out to:      %s\n  accepts connections:  TCP port %s\n"
                 "  carries other computers' Alternet traffic: yes"
                 % (", ".join(preview["connect"]) or "nobody",
                    ", ".join(map(str, sorted(set(settings["listen"]) | {port})))))
        self.require_yes("Save these settings, open the port and start the relay?")
        self.start_long(*(["relay", "--port", str(port)] + (["--join", join] if join else [])
                          + ([] if mirror else ["--no-mirror"])))

    def lab(self):
        self.say("\nBrowser node: adds a page at /lab to your web gate where a visitor runs Alternet inside their own "
                 "browser. It installs extra third-party files into %s" % os.path.join(self.home.path, "lab"))
        self.say("The page reaches the network through a relay on this computer at port %d, so also run a relay here "
                 "(from a separate home if the gate uses this one)." % RELAY_PORT)
        self.ensure_home()
        try:
            from . import labsetup
        except ImportError:
            self.say("This build does not include the browser node installer.")
            return
        self.say("Current state: %s" % labsetup.status(self.home))
        force = False
        if os.path.lexists(os.path.join(self.home.path, "lab")):
            force = self.confirm("There is already a lab folder. Replace it completely (files you added to it are lost)?")
            if not force:
                self.say("Kept the existing files.")
                return
        snapshot = clean_path(self.ask("Snapshot file you already have (Enter if none)"))
        if snapshot and not os.path.isfile(snapshot):
            self.say("No such file: %s" % snapshot)
            return
        self.say("Installing downloads third-party files (from the npm registry, GitHub and y-0-x.com) and accepts them "
                 "only if they match known checksums. Serving them to visitors makes you their distributor; see "
                 "their licences.")
        self.require_yes("Download and install now?")
        args = ["lab", "install"] + (["--snapshot", snapshot] if snapshot else []) + (["--force"] if force else [])
        if self.alternet(*args) != 0:
            self.say("The browser node was not installed completely. The messages above say why.")
        else:
            self.say("Done. Start the web gate (choice 5) and open /lab/ on it.")

    def status(self):
        from . import __version__
        self.say("\nAlternet %s\nHome folder: %s" % (__version__, self.home.path))
        if not self.home.exists():
            self.say("Not set up yet. Any other choice offers to create it.")
            return
        s, store = self.home.settings(), self.home.store()
        sites = store.sites()
        if os.path.exists(self.home.key_file):
            me = self.home.key().public_bytes().hex()
            mine = [sid for sid in sites if store.info(sid)["owner"] == me]
            self.say("Owner public key: %s" % me)
        else:
            mine = []
            self.say("Owner key: missing")
        self.say("Sites stored: %d (%d published by you, %d pinned)" % (len(sites), len(mine), len(self.home.pins())))
        for sid in mine:
            self.say("  %s  %s" % (sid, store.info(sid)["name"]))
        self.say("Network settings (what a running node would do):")
        self.describe_network()
        if os.path.exists(os.path.join(self.home.path, "node.identity")):
            try:
                from . import net
                self.say("Node address: %s" % net.node_address(self.home))
            except (ImportError, SystemExit):
                pass
        try:
            from . import labsetup
            self.say("Browser node, %s" % labsetup.status(self.home))
        except ImportError:
            pass

    # ------------------------------------------------------------- the loop
    def loop(self):
        self.say("Welcome to Alternet. Type a number and press Enter. Ctrl-C goes back.")
        while True:
            self.say("\n" + TITLE)
            for i, (label, _) in enumerate(CHOICES, 1):
                self.say("  %d. %s" % (i, label))
            self.say("  0. Quit")
            try:
                choice = self.ask("Your choice").lower()
                if choice in ("0", "q", "quit"):
                    break
                if not (choice.isdigit() and 1 <= int(choice) <= len(CHOICES)):
                    self.say("Type a number from 0 to %d." % len(CHOICES))
                    continue
            except (EOFError, KeyboardInterrupt):
                self.say("")
                break
            try:
                getattr(self, CHOICES[int(choice) - 1][1])()
            except Back:
                pass
            except KeyboardInterrupt:
                self.say("\nCancelled.")
            except EOFError:
                self.say("")
                break
            except SystemExit as e:
                if e.code not in (None, 0):
                    self.say(str(e.code))
            except Exception as e:          # a damaged file or a full disk must not end in a traceback
                self.say("That did not work: %s: %s" % (type(e).__name__, e))
        self.say("Goodbye.")
        return 0


def run(home, ask=input, say=print):
    try:
        import readline  # noqa: F401  (line editing at the prompts, where available)
    except ImportError:
        pass
    return Menu(home, ask=ask, say=say).loop()
