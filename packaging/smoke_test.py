"""Check a built Alternet program end to end: python packaging/smoke_test.py PATH-TO-BINARY

Everything happens in temporary homes. It never uses ~/.alternet and contacts no outside computer: the network
checks run between processes on this machine (one of them briefly listens on a free TCP port), and every process
it starts is stopped before it returns. Standard library only."""
import base64, io, os, re, shutil, signal, socket, subprocess, sys, tarfile, tempfile, time, urllib.request

BIN = None
procs = []


def check(ok, what, detail=""):
    print("%s %s" % ("ok  " if ok else "FAIL", what), flush=True)
    if not ok:
        raise SystemExit("smoke test failed: %s\n%s" % (what, detail))


def clean_env(tmp):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "ALTERNET", "_PYI", "COLORTERM", "TERMINFO"))}
    env.update(HOME=os.path.join(tmp, "userhome"), ALTERNET_HOME=os.path.join(tmp, "unused"), TERM="xterm-256color")
    return env


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def alternet(env, *args, stdin="", timeout=90):
    r = subprocess.run([BIN, *args], input=stdin, env=env, capture_output=True, text=True, timeout=timeout)
    return r.returncode, r.stdout + r.stderr


def start(env, log, *args):
    p = subprocess.Popen([BIN, *args], env=env, stdin=subprocess.DEVNULL, stdout=open(log, "wb"),
                         stderr=subprocess.STDOUT, start_new_session=True)
    procs.append(p)
    return p


def stop(p):
    for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGKILL):
        if p.poll() is not None:
            break
        try:
            os.killpg(p.pid, sig)
            p.wait(timeout=8)
        except (OSError, subprocess.TimeoutExpired):
            pass


def get(url, timeout=20):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return r.status, r.read()


def wait_port(port, p, log):
    end = time.time() + 40
    while time.time() < end and p.poll() is None:
        try:
            socket.create_connection(("127.0.0.1", port), timeout=1).close()
            return
        except OSError:
            time.sleep(0.3)
    check(False, "server came up on port %d" % port, open(log, errors="replace").read())


def terminal_session(port, target, expect, timeout=60):
    """Open the browser terminal's WebSocket and read until `expect` appears."""
    s = socket.create_connection(("127.0.0.1", port), timeout=10)
    host = "127.0.0.1:%d" % port
    s.sendall(("GET /terminal/ws?open=%s&cols=100&rows=30 HTTP/1.1\r\nHost: %s\r\nOrigin: http://%s\r\n"
               "Upgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Version: 13\r\n"
               "Sec-WebSocket-Key: %s\r\n\r\n" % (target, host, host, base64.b64encode(os.urandom(16)).decode())).encode())
    got, end = b"", time.time() + timeout
    s.settimeout(2)
    try:
        while time.time() < end and expect not in got:
            try:
                chunk = s.recv(4096)
            except socket.timeout:
                continue
            if not chunk:
                break
            got += chunk
    finally:
        s.close()
    return got


def pty_run(env, args, expect, send=b"", timeout=40):
    """Run the program on a pseudo-terminal until `expect` shows, then type `send` and wait for it to exit."""
    import pty, select
    pid, fd = pty.fork()
    if pid == 0:
        os.execve(BIN, [BIN, *args], env)
    got, end, sent, code = b"", time.time() + timeout, False, None
    try:
        while time.time() < end:
            if select.select([fd], [], [], 0.3)[0]:
                try:
                    chunk = os.read(fd, 4096)
                except OSError:
                    chunk = b""
                if not chunk:
                    break
                got += chunk
            if expect in got and not sent:
                time.sleep(0.5)
                os.write(fd, send)
                sent = True
    finally:
        done = os.waitpid(pid, os.WNOHANG)
        for _ in range(20):
            if done[0]:
                break
            time.sleep(0.2)
            done = os.waitpid(pid, os.WNOHANG)
        if done[0]:
            code = os.waitstatus_to_exitcode(done[1]) if hasattr(os, "waitstatus_to_exitcode") else done[1] >> 8
        else:
            os.kill(pid, signal.SIGKILL)
            os.waitpid(pid, 0)
        os.close(fd)
    return got, code


def main():
    global BIN
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    BIN = os.path.abspath(sys.argv[1])
    tmp = tempfile.mkdtemp(prefix="alternet-smoke-")
    os.makedirs(os.path.join(tmp, "userhome"))
    env = clean_env(tmp)
    a, b = os.path.join(tmp, "a"), os.path.join(tmp, "b")
    try:
        code, out = alternet(env, "--version")
        check(code == 0 and out.startswith("alternet "), "--version: " + out.strip(), out)
        for answer, what in (("0\n", "quit"), ("", "end of input")):
            code, out = alternet(env, "--home", a, "setup", stdin=answer)
            check(code == 0 and "Goodbye." in out and "Traceback" not in out, "setup menu: " + what, out)
        code, out = alternet(env, "--home", a, "setup", stdin="8\n0\n")
        check(code == 0 and "Not set up yet" in out and not os.path.exists(a), "setup status creates nothing", out)

        pages = os.path.join(tmp, "pages")
        os.makedirs(pages)
        with open(os.path.join(pages, "index.md"), "w") as f:
            f.write("# Smoke site\n\nhello from the packaged build\n")
        # publish through the menu: it runs this program again as a child, the frozen self-spawn
        code, out = alternet(env, "--home", a, "setup",
                             stdin="2\ny\n%s\nsmoke\nn\nn\ny\nn\n0\n" % pages)
        check(code == 0 and "Site ID:" in out, "menu: create a home and publish a folder", out)
        sid = out.split("Site ID:")[1].split()[0]
        code, out = alternet(env, "--home", a, "read", sid, "--offline")
        check(code == 0 and "hello from the packaged build" in out, "read the published page", out)
        code, out = alternet(env, "tour", "--fast")
        check(code == 0 and "REJECTED" in out, "tour (signing and verification)", out)
        code, out = alternet(env, "--home", a, "lab", "status")
        check(code == 0 and "not installed" in out, "lab status", out)
        got, code = pty_run(env, ["--home", a, "bbs", sid], b"hello from the packaged build", send=b"q")
        check(b"hello from the packaged build" in got and code == 0, "terminal browser on a terminal (curses)",
              got.decode(errors="replace")[-1500:])

        # two processes over Reticulum on this machine: a publisher that listens, a web gate that fetches from it
        link, web = free_port(), free_port()
        check(alternet(env, "--home", a, "listen", str(link))[0] == 0, "configure a listening port")
        check(alternet(env, "--home", b, "init", "--no-auto", "--standalone")[0] == 0, "init a second home")
        alternet(env, "--home", b, "connect", "127.0.0.1:%d" % link)
        code, out = alternet(env, "--home", a, "address")
        check(code == 0, "node address (Reticulum loads)", out)
        address = out.split("node address:")[1].split()[0]
        node_log, gate_log, app_log = (os.path.join(tmp, n) for n in ("node.log", "gate.log", "app.log"))
        node = start(env, node_log, "--home", a, "node")
        wait_port(link, node, node_log)
        code, out = alternet(env, "--home", b, "read", "%s@%s" % (sid, address), "--wait", "30")
        check(code == 0 and "hello from the packaged build" in out, "fetch a site between two nodes",
              out + open(node_log, errors="replace").read())
        stop(node)

        # an app served from home a (unsandboxed, a fixed harmless command), opened in the browser terminal
        host = start(env, app_log, "--home", a, "app-serve", "--no-sandbox", "--", "/bin/sh", "-c",
                     "echo smoke-app-ok; sleep 20")
        wait_port(link, host, app_log)
        end, app_address = time.time() + 30, None
        while time.time() < end and not app_address:
            found = re.search(r"\b[0-9a-f]{32}\b", open(app_log, errors="replace").read())
            app_address = found.group(0) if found else None
            time.sleep(0.3)
        check(bool(app_address), "app host prints its address", open(app_log, errors="replace").read())
        gate = start(env, gate_log, "--home", b, "gateway", "--port", str(web))
        wait_port(web, gate, gate_log)
        base = "http://127.0.0.1:%d" % web
        for path, needle in (("/", b"term.js"), ("/terminal/xterm.js", b""), ("/terminal/xterm.css", b".xterm"),
                             ("/terminal/term.js", b""), ("/terminal/LICENSE-xterm.txt", b"xterm.js authors"),
                             ("/bbs", b"Sites on this node"), ("/s/%s/" % sid, b"hello from the packaged build")):
            status, body = get(base + path)
            check(status == 200 and len(body) > 100 and needle in body, "gateway %s (%d bytes)" % (path, len(body)))
        status, body = get(base + "/core.tgz")
        with tarfile.open(fileobj=io.BytesIO(body), mode="r:gz") as tf:
            members = {m.name: m for m in tf.getmembers()}
        wanted = ("pyproject.toml", "alternet/cli.py", "alternet/web/xterm.js", "alternet/labpage/lab.js")
        check(all(n in members and members[n].isfile() for n in wanted), "gateway /core.tgz holds the real source",
              str(sorted(members)[:20]))
        got = terminal_session(web, app_address, b"smoke-app-ok")
        check(b"smoke-app-ok" in got, "browser terminal opens an app (the gateway runs this program again)",
              got.decode(errors="replace")[-1500:] + open(app_log, errors="replace").read())
        print("smoke test passed")
    finally:
        for p in procs:
            stop(p)
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
