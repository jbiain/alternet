# Runs inside the in-browser Linux. The machine is saved while this waits for its first choice (no keys exist yet).
# The page sends "open ADDRESS" or "shell"; when that ends, a hidden marker tells the page to show its menu again.
# 178.128.165.25:4242 below is only a label. The guest has no real network: the page turns that connection into a
# WebSocket to whichever server sent it, and that server (alternet/lab.py) pipes it to its own local relay.
import os, sys, random, shutil, signal, subprocess, termios
import RNS, alternet.cli, alternet.apphost, alternet.net
from alternet.home import Home

fd = sys.stdin.fileno()
normal, quiet = termios.tcgetattr(fd), termios.tcgetattr(fd)
quiet[3] &= ~termios.ECHO                                   # the page's command is not shown
signal.signal(signal.SIGINT, signal.SIG_IGN)                # Ctrl-C is for the app or shell, not for this loop
shutil.rmtree("h", ignore_errors=True)


def read_line():
    line = b""
    while not line.endswith(b"\n"):                         # byte by byte: nothing typed ahead is swallowed
        c = os.read(fd, 1)
        if not c:
            raise SystemExit
        line += c
    return line.decode("utf-8", "replace").strip()


def open_app(target):
    pid = os.fork()                                         # a fresh process per app, with the libraries already loaded
    if pid:
        return os.waitpid(pid, 0)[1] >> 8
    code = 1
    try:
        signal.signal(signal.SIGINT, signal.default_int_handler)
        random.seed()                                       # the saved memory holds the generator state
        if not os.path.isdir("h"):                          # one identity per page load
            Home("h").init(auto=False, standalone=True, connect=["178.128.165.25:4242"])
        alternet.cli.main(["--home", "h", "open", target])
        code = 0
    except SystemExit as e:
        if isinstance(e.code, str):
            print(e.code, file=sys.stderr)
        else:
            code = e.code or 0
    except BaseException as e:
        print("alternet: %s" % (e or type(e).__name__), file=sys.stderr)
    finally:
        sys.stdout.flush(); sys.stderr.flush()
        os._exit(code)


termios.tcsetattr(fd, termios.TCSADRAIN, quiet)
print("PRE" + "LOADED", flush=True)
while True:
    line = read_line()
    termios.tcsetattr(fd, termios.TCSADRAIN, normal)
    if line == "shell":
        print("Linux running in your browser. Type exit to return to the menu.", flush=True)
        code = subprocess.call(["/bin/sh", "-i"], preexec_fn=lambda: signal.signal(signal.SIGINT, signal.SIG_DFL))
        code = 0
    elif line.startswith("open "):
        code = open_app(line[5:])
    else:
        termios.tcsetattr(fd, termios.TCSADRAIN, quiet)
        continue
    termios.tcsetattr(fd, termios.TCSADRAIN, quiet)
    sys.stdout.write("\033]777;y0x-ready;%d\007" % code)
    sys.stdout.flush()
