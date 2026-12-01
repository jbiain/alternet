"""Optional experiment page at /lab: a saved Linux machine that runs the Alternet client inside the visitor's own
browser. Off unless <home>/lab/ exists (alternet/labsetup.py assembles it; the third-party files are not part of this
repository). Its only network route is a WebSocket piped to this machine's Alternet relay, so it cannot be used to
reach anything else.

The saved machine was told to connect to a fixed address (see browser-node/preload.py). That address is only a label:
the page turns the connection into the WebSocket, and this module always sends it to RELAY below, on this machine."""
import base64, hashlib, json, os, re, select, socket, threading, time
from .webterm import GUID, _frame, _parse, apps_json

RELAY = ("127.0.0.1", 4242)
MAX_PIPES, MAX_PER_CLIENT, MAX_SECONDS, IDLE_SECONDS, MAX_BYTES = 6, 2, 3600, 900, 20 * 1000 * 1000
downloads = threading.BoundedSemaphore(8)
_lock, _pipes = threading.Lock(), {}                       # client address -> open pipes
SAFE = re.compile(r"^(?:[A-Za-z0-9_-][A-Za-z0-9_.-]*/)*[A-Za-z0-9_-][A-Za-z0-9_.-]*\Z")   # no dot-files, no ".."
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript", ".mjs": "text/javascript", ".css": "text/css",
         ".wasm": "application/wasm", ".md": "text/plain; charset=utf-8", ".txt": "text/plain; charset=utf-8"}
CSP = ("default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; style-src 'self' 'unsafe-inline'; "
       "connect-src 'self' ws: wss: data: blob:; worker-src 'self' blob:; img-src 'self' data:; base-uri 'none'; "
       "form-action 'none'; frame-ancestors 'none'")


def _empty(h, code, extra=()):
    h.send_response(code)
    for k, v in extra:
        h.send_header(k, v)
    h.send_header("Content-Length", "0")
    h.end_headers()


def _json(h, text):
    data = text.encode()
    h.send_response(200)
    for k, v in (("Content-Type", "application/json"), ("Content-Length", str(len(data))), ("Cache-Control", "no-store"),
                 ("X-Robots-Tag", "noindex, nofollow")):
        h.send_header(k, v)
    h.end_headers()
    if not getattr(h, "_head_only", False):
        h.wfile.write(data)


def _site_json(home):
    """Only the gate's public name: nothing else from its configuration is needed by the page."""
    try:
        from . import siteconf
    except ImportError:
        return "{}"                                        # the page then uses its own neutral name
    return json.dumps({"name": siteconf.load(home)["name"]})


def handle_get(h, path):
    """Serve /lab. Returns False if the feature is not installed, so the gateway answers as for any unknown page."""
    root = os.path.join(h.server.home.path, "lab")
    if not os.path.isdir(root):
        return False
    if path == "/lab":
        _empty(h, 301, [("Location", "/lab/")])
        return True
    if path == "/lab/relay":
        _relay(h)
        return True
    name = path[len("/lab/"):] or "index.html"
    if name == "apps.json":                                # the same launcher list as the main page
        _json(h, apps_json(h.server.home))
        return True
    if name == "site.json":
        _json(h, _site_json(h.server.home))
        return True
    full = os.path.realpath(os.path.join(root, name))
    if not SAFE.match(name) or not full.startswith(os.path.realpath(root) + os.sep) or not os.path.isfile(full):
        return False
    _file(h, full)
    return True


def _file(h, full):
    ctype = TYPES.get(os.path.splitext(full)[1], "application/octet-stream")
    rng = re.match(r"bytes=(\d+)-(\d*)\Z", h.headers.get("Range", ""))
    send, encoded = full, False
    if not rng and "gzip" in h.headers.get("Accept-Encoding", "") and os.path.isfile(full + ".gz"):
        send, encoded = full + ".gz", True
    st = os.stat(send)
    size, etag = st.st_size, '"%x-%x"' % (st.st_size, int(st.st_mtime))
    common = [("ETag", etag), ("Cache-Control", "no-cache"), ("X-Robots-Tag", "noindex, nofollow"),
              ("X-Content-Type-Options", "nosniff"), ("Vary", "Accept-Encoding")]
    if not rng and h.headers.get("If-None-Match") == etag:              # a returning visitor downloads nothing again
        return _empty(h, 304, common)
    a, b = 0, size - 1
    if rng:
        a, b = int(rng.group(1)), min(int(rng.group(2) or size - 1), size - 1)
        if a > b:
            return _empty(h, 416, [("Content-Range", "bytes */%d" % size)])
    head = getattr(h, "_head_only", False)
    if not head and not downloads.acquire(timeout=10):
        return _empty(h, 503, [("Retry-After", "10")])
    try:
        h.send_response(206 if rng else 200)
        for k, v in common + [("Content-Type", ctype), ("Content-Length", str(b - a + 1)), ("Accept-Ranges", "bytes")]:
            h.send_header(k, v)
        if rng:
            h.send_header("Content-Range", "bytes %d-%d/%d" % (a, b, size))
        if encoded:
            h.send_header("Content-Encoding", "gzip")
        if ctype.startswith("text/html"):
            h.send_header("Content-Security-Policy", CSP)
        h.end_headers()
        if head:
            return
        h.connection.settimeout(60)
        with open(send, "rb") as f:
            f.seek(a)
            left = b - a + 1
            while left:
                chunk = f.read(min(left, 65536))
                if not chunk:
                    break
                left -= len(chunk)
                h.wfile.write(chunk)
    finally:
        if not head:
            downloads.release()


def _claim(client):
    with _lock:
        if sum(_pipes.values()) >= MAX_PIPES or _pipes.get(client, 0) >= MAX_PER_CLIENT:
            return False
        _pipes[client] = _pipes.get(client, 0) + 1
        return True


def _release(client):
    with _lock:
        _pipes[client] -= 1
        if not _pipes[client]:
            del _pipes[client]


def _relay(h):
    import urllib.parse
    key = h.headers.get("Sec-WebSocket-Key")
    if (h.headers.get("Upgrade", "").lower() != "websocket" or not key
            or urllib.parse.urlparse(h.headers.get("Origin", "")).netloc != h.headers.get("Host", "")):
        return _empty(h, 403)
    # behind the local reverse proxy the real address is the last X-Forwarded-For entry
    client = h.headers.get("X-Forwarded-For", h.client_address[0]).split(",")[-1].strip()
    if not _claim(client):
        return _empty(h, 503, [("Retry-After", "60")])
    up = None
    try:
        try:
            up = socket.create_connection(RELAY, timeout=10)
        except OSError:
            return _empty(h, 502)
        h.send_response(101)
        h.send_header("Upgrade", "websocket")
        h.send_header("Connection", "Upgrade")
        h.send_header("Sec-WebSocket-Accept", base64.b64encode(hashlib.sha1(key.encode() + GUID).digest()).decode())
        h.end_headers()
        h.wfile.flush()
        _pump(h.connection, up)
    finally:
        if up:
            up.close()
        h.close_connection = True
        _release(client)


def _pump(web, up):
    web.settimeout(30)
    up.settimeout(30)
    start = last = time.time()
    buf, moved = b"", 0
    try:
        while time.time() - start < MAX_SECONDS and time.time() - last < IDLE_SECONDS and moved < MAX_BYTES:
            for s in select.select([web, up], [], [], 5)[0]:
                data = s.recv(65536)
                if not data:
                    return
                last, moved = time.time(), moved + len(data)
                if s is up:
                    web.sendall(_frame(data))
                    continue
                buf += data
                while True:
                    frame = _parse(buf)
                    if frame is None:
                        break
                    op, payload, buf = frame
                    if op == 8:
                        return
                    if op in (0, 2):
                        up.sendall(payload)
                    elif op == 9:
                        web.sendall(_frame(payload, 10))
    except (OSError, ValueError):
        pass
