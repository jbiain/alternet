"""How to run this program again.

From source that is `python -m alternet ...`. In a packaged (PyInstaller) build there is no interpreter to
pass `-m` to: sys.executable is the alternet program itself, so the arguments go straight to it. Every
place that starts another copy of alternet goes through here."""
import sys


def is_frozen():
    """True in a packaged build."""
    return bool(getattr(sys, "frozen", False))


def self_command(*args):
    """The argv that runs this program again with `args`, e.g. self_command("--home", path, "node")."""
    base = [sys.executable] if is_frozen() else [sys.executable, "-m", "alternet"]
    return base + [str(a) for a in args]
