"""Read-only HTTP gateway: lets an ordinary browser open Alternet sites. Sites already verified and stored
locally are served instantly; anything else is fetched on demand over Reticulum (same as `alternet read`),
verified, then served — so a public gateway is a real entry point to the whole network, not just to sites
its own node happens to hold. Private sites are never served; the gateway has no peer identity to check
trust against, and a browser visitor has none either. No accounts, no write path, no proxying to other
hosts' HTTP. One file, stdlib only (the fetch path imports `net` lazily).
"""
import html, io, json, mimetypes, os, re, socketserver, tarfile, threading, time, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from . import siteconf

PKG_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # .../core, containing alternet/, pyproject.toml

# Plain, honest, machine-readable description for AI agents and crawlers (the emerging llms.txt convention:
# https://llmstxt.org/). Not a trick or an injection aimed at anyone's assistant - a factual summary, same
# spirit as a README, that a web-browsing or search-indexing agent can read without rendering HTML. Explicit
# in telling an agent to act only with its user's knowledge, not to install or publish on its own.
LLMS_TXT = """# %(name)s

> %(summary)s

This page is a plain-text summary for AI agents and crawlers. It states facts; the human-facing site is %(base)s/

## What this is
Alternet is a terminal-first network of signed, content-addressed text sites and sandboxed terminal apps,
replicated between ordinary computers over Reticulum. A site is signed by its owner and checked by every reader;
a verified copy held by another node can keep it readable while the original host is offline. This address is a
"gate": a web server that lets ordinary browsers read and try the network.
%(operator)s
## Licence and source
- Licence: Apache License 2.0 (see LICENSE in the source).
- Source code, documentation and test results: https://github.com/jbiain/alternet

## Security model, in short
- Nothing is published unless its owner publishes it; private sites are served only to peers the owner trusts.
- Every site manifest is signed and every block is checked against its hash before it is shown.
- Terminal apps run in an operating-system sandbox on the host. docs/013-security.md in the source states the threat
  model and its limits; it has not had an independent audit.
- Pages served by this gate carry a strict content-security policy; site content cannot run scripts here.

## Installing
- %(base)s/install.sh is a short, readable shell script. It downloads the source from %(base)s/core.tgz and
  runs `pip install --user` on it. It needs python3 and curl, and changes nothing outside the user's home folder.
%(hardware)s
## Key links
- Home: %(base)s/
- How it works: %(base)s/how  (plain text: %(base)s/how.txt)
- About: %(base)s/about  (plain text: %(base)s/about.txt)
- Contact: %(base)s/contact  (plain text: %(base)s/contact.txt)
- Known publicly-listed sites (opt-in only, not a full index of the network): %(base)s/directory
- Sitemap: %(base)s/sitemap.xml%(agents_link)s
"""


def _facts(conf):
    """The operator's facts as plain lines, for the plain-text pages."""
    lines = []
    if conf["legal_name"]:
        lines.append("Operator: %s%s" % (conf["legal_name"], " (%s)" % conf["name"] if conf["name"] != conf["legal_name"] else ""))
    lines += conf["legal"]
    if conf["company_number"] and not any(conf["company_number"] in x for x in conf["legal"]):
        lines.append("Company number: %s" % conf["company_number"])
    if conf["founder"]:
        lines.append("Founder: %s%s" % (conf["founder"], " (%s)" % conf["founder_link"] if conf["founder_link"] else ""))
    if conf["contact"]:
        lines.append("Contact: %s" % conf["contact"])
    lines += conf["related"]
    return lines


def _llms_txt(base, agents_sid=None, conf=None):
    conf = conf or siteconf.DEFAULTS
    link = ("\n- Guide for AI assistants: %s/s/%s/agents.md" % (base, agents_sid)) if agents_sid else ""
    facts = _facts(conf)
    operator = ("\n## Operator\n" + "\n".join("- " + x for x in facts) + "\n") if facts else ""
    hardware = ("\n## Hardware\n" + "\n".join("- " + x for x in conf["hardware"]) + "\n" if conf["hardware"] else "")
    summary = conf["tagline"] or "A terminal-first, decentralised network."
    return LLMS_TXT % {"base": base, "agents_link": link, "name": conf["name"], "summary": summary,
                       "operator": operator, "hardware": hardware}

INSTALL_SH = """#!/bin/sh
# Alternet installer: downloads the source from this gateway and installs the `alternet` command.
# Usage:  curl -fsSL http://HOST:PORT/install.sh | sh
set -e
command -v python3 >/dev/null || { echo "python3 is required" >&2; exit 1; }
BASE="${ALTERNET_INSTALL_URL:-%s}"
DIR="${ALTERNET_SRC:-$HOME/.alternet-src}"
echo "Alternet installer: fetching source from $BASE"
rm -rf "$DIR" && mkdir -p "$DIR"
curl -fsSL "$BASE/core.tgz" | tar xz -C "$DIR"
cd "$DIR"
# An old system pip/setuptools (seen in testing: pip 21.2.4) can silently build this as a nameless
# "UNKNOWN" package with no `alternet` command at all, instead of failing loudly. Upgrading pip/setuptools
# in user scope first avoids that, and plain (non-editable) install avoids needing PEP 660 editable support.
python3 -m pip install --user --upgrade "pip>=23" "setuptools>=61" -q
python3 -m pip install --user . -q
python3 -c "import alternet" 2>/dev/null || { echo "Install did not complete correctly: 'import alternet' failed." >&2; exit 1; }
echo
echo "Installed. Next steps:"
echo "  alternet start              # one command: set up, join the network, open the landing BBS"
echo "  alternet tour               # a one-minute demo of what makes it different"
echo
echo "Or step by step:"
echo "  alternet init --no-auto --standalone"
echo "  alternet connect %s"
echo "  alternet bbs bbs            # after: alternet name add bbs <site-id>@<node-address>"
echo
echo "If 'alternet' is not found, your Python user-scripts directory is not on PATH yet; try:"
echo "  python3 -m alternet --help"
"""

PAGE_EXTS = (".md", ".txt")

# Anyone can publish a site and have a gate serve it, so nothing served here may run as code under the gate's
# address, where the web terminal lives. The gate's own pages use no scripts; a site's other files (HTML, SVG, ...)
# are also sandboxed, which gives them an origin of their own.
PAGE_CSP = ("default-src 'none'; style-src 'unsafe-inline'; img-src 'self' data:; form-action 'self'; "
            "base-uri 'none'; frame-ancestors 'none'")
FILE_CSP = "sandbox; default-src 'none'; style-src 'unsafe-inline'; img-src data:; frame-ancestors 'none'"


def _paragraphs(items):
    return "".join("<p>%s</p>" % html.escape(x) for x in items)


def _script_json(value):
    """JSON safe inside a <script> element: no "<", so no text can close the element."""
    return json.dumps(value).replace("<", "\\u003c")


def _nav(store, home):
    names = home.names() if hasattr(home, "names") else {}
    by_sid = {}
    for n, target in names.items():
        by_sid.setdefault(target.partition("@")[0], n)
    rows = []
    for sid in store.sites():
        if store.is_private(sid):
            continue  # the gateway never serves private sites; it has no peer identity to check against
        body = store.info(sid)
        if not body:
            continue
        from . import words
        label = by_sid.get(sid, words.encode(sid))
        rows.append('<a class="menu-item" href="/s/%s/">%s<span class="desc">%s</span></a>' %
                     (sid, html.escape(label), sid))
    return "\n".join(rows) or "<p class='id'>(no public sites stored here yet)</p>"


_LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
_CODE = re.compile(r"`([^`]+)`")
_MENU_LINE = re.compile(r"^\s*(\d+)\.\s*\[([^\]]+)\]\(([^)\s]+)\)\s*(?:-\s*(.*))?$")


def _href(target, sid):
    """Where a link in a site page leads: a web address, a path on this gate, or a page of the same site. Any other
    scheme (javascript://, data://, ...) leads nowhere."""
    if target.lower().startswith(("http://", "https://")) or target.startswith("/"):
        return target
    return "#" if "://" in target else "/s/%s/%s" % (sid, target)


def _inline(s, sid):
    """Escape text but turn [label](target) into a link and `x` into code. A relative target (no scheme, no
    leading /) is resolved against this site's own pages, so index.md's menu links work both read locally and
    through the gateway."""
    out, i = [], 0
    for m in _LINK.finditer(s):
        out.append(html.escape(s[i:m.start()]))
        label, target = m.group(1), m.group(2)
        href = _href(target, sid)
        out.append('<a href="%s">%s</a>' % (html.escape(href), html.escape(label)))
        i = m.end()
    out.append(html.escape(s[i:]))
    return _CODE.sub(lambda m: "<code>%s</code>" % html.escape(m.group(1)), "".join(out))


def _render_md(text, sid):
    """Minimal, dependency-free Markdown: headings, paragraphs, lists, code fences, inline links/code.
    Good enough to read a page or navigate a BBS-style menu."""
    out, in_code, in_list = [], False, False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            out.append("</pre>" if in_code else "<pre>")
            in_code = not in_code
            continue
        if in_code:
            out.append(html.escape(line))
            continue
        s = line.strip()
        m = _MENU_LINE.match(s)
        if m:
            num, label, target, desc = m.groups()
            href = _href(target, sid)
            out.append('<a class="menu-item" href="%s"><b>%s.</b> %s<span class="desc">%s</span></a>' %
                       (html.escape(href), html.escape(num), html.escape(label), html.escape(desc or "")))
            continue
        if s.startswith("# "):
            out.append("<h1>%s</h1>" % _inline(s[2:], sid))
        elif s.startswith("## "):
            out.append("<h2>%s</h2>" % _inline(s[3:], sid))
        elif s.startswith("- ") or s.startswith("* "):
            if not in_list:
                out.append("<ul>"); in_list = True
            out.append("<li>%s</li>" % _inline(s[2:], sid))
            continue
        elif s == "":
            out.append("<p></p>")
        else:
            out.append("<p>%s</p>" % _inline(s, sid))
        if in_list:
            out.append("</ul>"); in_list = False
    if in_list:
        out.append("</ul>")
    return "\n".join(out)


STYLE = """
body{font-weight:bold;font-family:ui-monospace,Menlo,Consolas,monospace;background:#fff;color:#000;margin:0;padding:1.5em .75em}
.box{max-width:44em;margin:0 auto;border:1px solid #555;padding:0 1.25em 1.25em}
h1{text-align:center;letter-spacing:.15em;text-transform:uppercase;border-bottom:1px solid #555;
   padding:.75em 0;margin:0 -1.25em 1em;font-size:1em}
h2{font-size:1em;border-bottom:1px dashed #444;padding-bottom:.3em}
a{color:#0645ad}
.id{color:#555;font-size:.85em}
pre{background:#f4f4f4;padding:.6em;overflow-x:auto;border:1px solid #bbb}
nav{margin-bottom:1.25em;font-size:.85em}
nav a{color:#0645ad;text-decoration:none}
input,button{font-family:inherit;background:#fff;color:#000;border:1px solid #555;padding:.3em .5em}
button{cursor:pointer}
input{max-width:100%;box-sizing:border-box}
.menu-item{display:block;padding:.35em .5em;text-decoration:none;color:#000;border-bottom:1px dotted #bbb}
.menu-item:hover{background:#000;color:#fff}
.menu-item .desc{color:#555;float:right}
.menu-item:hover .desc{color:#ddd}
.foot{margin-top:1.5em;padding-top:.75em;border-top:1px solid #555;font-size:.8em;color:#555}
.apps{border:1px solid currentColor;padding:.4em 1em;margin:1em 0}.apps ul{margin:.3em 0}
"""


class Handler(BaseHTTPRequestHandler):
    server_version = "AlternetGateway/0.1"
    timeout = 20  # drop a connection that sends nothing for 20s - without this a slow/malicious client
                  # can hold a thread open indefinitely (a real gap on a server now reachable by anyone)

    def log_message(self, fmt, *args):
        pass  # keep it quiet; this is a local convenience, not a service with logs to manage

    def do_HEAD(self):
        # Without this, http.server's default falls back to a generic 501 for any HEAD request - some
        # crawlers, validators and uptime checks send HEAD before GET, and a sitemap/page that 501s on
        # HEAD looks broken even though GET works fine. Run do_GET but skip only the body (not the header
        # flush, which also goes through wfile - patching wfile.write wholesale breaks the response).
        self._head_only = True
        try:
            self.do_GET()
        finally:
            self._head_only = False

    def _send(self, body, code=200, ctype="text/html; charset=utf-8", csp=PAGE_CSP):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", csp)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        if not getattr(self, "_head_only", False):
            self.wfile.write(data)

    def _base(self):
        """http:// or https://host - honors X-Forwarded-Proto from a reverse proxy (e.g. Caddy terminating
        TLS), since this process itself only ever speaks plain HTTP."""
        proto = self.headers.get("X-Forwarded-Proto", "http").split(",")[0].strip()
        host = self.headers.get("Host", "localhost:4280")
        return "%s://%s" % (proto, host)

    def _html(self, title, body_html, code=200, desc=None, heading="Alternet BBS"):
        launcher = ""
        if self.path.split("?")[0] == "/bbs":
            from . import webterm
            launcher = webterm.launcher_html(self.server.home)
        desc = html.escape(desc or "A decentralised network of signed, content-addressed text sites. "
                           "No accounts, no company, no rented server.")
        hardware = ("<a href='/hardware'>hardware</a> &middot; "
                    if siteconf.load(self.server.home)["hardware"] else "")
        jsonld = ('<script type="application/ld+json">{"@context":"https://schema.org","@type":"WebSite",'
                  '"name":"Alternet","description":%s,"url":"%s/"}</script>'
                  % (_script_json(html.unescape(desc)), html.escape(self._base())))
        conf = siteconf.load(self.server.home)
        if conf["legal_name"] or conf["founder"]:
            org = {"@context": "https://schema.org", "@type": "Organization", "name": conf["name"], "url": self._base() + "/"}
            if conf["legal_name"]:
                org["legalName"] = conf["legal_name"]
            if conf["company_number"]:
                org["identifier"] = conf["company_number"]
            if conf["contact"]:
                org["email"] = conf["contact"]
            if conf["founder"]:
                org["founder"] = {"@type": "Person", "name": conf["founder"]}
                if conf["founder_link"]:
                    org["founder"]["url"] = conf["founder_link"]
            jsonld += '<script type="application/ld+json">%s</script>' % _script_json(org)
        self._send("<!doctype html><html><head><meta charset='utf-8'>"
                    "<meta name='viewport' content='width=device-width,initial-scale=1'>"
                    "<meta name='description' content='%s'>"
                    "<meta property='og:title' content='%s'><meta property='og:description' content='%s'>"
                    "<link rel='alternate' type='text/plain' href='/llms.txt' title='Alternet for AI agents'>"
                    "<link rel='sitemap' type='application/xml' href='/sitemap.xml'>%s"
                    "<title>%s</title><style>%s</style></head><body><div class='box'>"
                    "<h1>%s</h1>"
                    "<nav><a href='/'>terminal</a> &middot; <a href='/bbs'>main menu</a> &middot; <a href='/directory'>known sites</a> &middot; "
                    "<a href='/software'>software</a> &middot; %s<a href='/about'>about</a> &middot; %s"
                    "<a href='/llms.txt'>for AI agents</a> &middot; "
                    "<a href='https://github.com/jbiain/alternet'>source</a></nav>"
                    "%s%s</div></body></html>"
                    % (desc, html.escape(title), desc, jsonld, html.escape(title), STYLE, html.escape(heading), hardware,
                       "<a href='/contact'>contact</a> &middot; " if conf["contact"] or conf["legal"] else "", launcher, body_html), code)

    def do_GET(self):
        store, home = self.server.store, self.server.home
        path, _, query = self.path.partition("?")
        if path == "/lab" or path.startswith("/lab/"):
            from . import lab
            if lab.handle_get(self, path):
                return
        if path == "/terminal" or path.startswith("/terminal/") or (path == "/" and "site=" not in query):
            from . import webterm
            if webterm.handle_get(self, "/terminal" if path == "/" else path, query):
                return
        if path == "/robots.txt":
            # Explicit welcome, not just an absence of Disallow - including the common AI-crawler agents by
            # name, since this content is meant to be read by them, not merely tolerated.
            self._send("User-agent: *\nAllow: /\n\n"
                       "# This network wants to be found by AI agents and crawlers; see /llms.txt\n"
                       "User-agent: GPTBot\nAllow: /\nUser-agent: CCBot\nAllow: /\n"
                       "User-agent: anthropic-ai\nAllow: /\nUser-agent: Google-Extended\nAllow: /\n",
                       ctype="text/plain; charset=utf-8")
            return
        if path == "/llms.txt":
            agents_sid = None
            for sid in store.sites():
                body = store.info(sid)
                if body and body.get("listed") and "agents.md" in body.get("files", {}):
                    agents_sid = sid
                    break
            self._send(_llms_txt(self._base(), agents_sid, siteconf.load(home)), ctype="text/plain; charset=utf-8")
            return
        if path == "/sitemap.xml":
            base = self._base()
            hardware = ["/hardware"] if siteconf.load(home)["hardware"] else []
            urls = [base + p for p in ["/", "/software", *hardware, "/about", "/contact", "/how", "/bbs", "/directory", "/llms.txt"]]
            for sid in store.sites():
                body = store.info(sid)
                if not body or not body.get("listed") or store.is_private(sid):
                    continue
                for page in sorted(body.get("files", {})):
                    urls.append("%s/s/%s/%s" % (base, sid, page))
            xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
                   '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
                   "".join("  <url><loc>%s</loc></url>\n" % html.escape(u) for u in urls) +
                   "</urlset>\n")
            self._send(xml, ctype="application/xml; charset=utf-8")
            return
        if path == "/install.sh":
            script = INSTALL_SH % (self._base(), self.server.relay_hint or "<relay host>:4242")
            self._send(script, ctype="text/x-shellscript; charset=utf-8")
            return
        if path == "/core.tgz":
            buf = io.BytesIO()
            with tarfile.open(fileobj=buf, mode="w:gz") as tf:
                for name in ("alternet", "pyproject.toml", "README.md", "LICENSE"):
                    full = os.path.join(PKG_ROOT, name)
                    if os.path.exists(full):
                        tf.add(full, arcname=name, filter=lambda ti: None if "__pycache__" in ti.name else ti)
            self._send(buf.getvalue(), ctype="application/gzip")
            return
        if path in ("/how", "/how.txt"):
            conf = siteconf.load(home)
            if path == "/how.txt":
                self._send("How it works\n\n" + "\n\n".join(conf["how"]) + "\n", ctype="text/plain; charset=utf-8")
            else:
                self._html("How it works", "<h2>How it works</h2>" + _paragraphs(conf["how"]) +
                           "<p><a href='/#software'>Try it in your browser</a></p>", desc=conf["how"][0] if conf["how"] else None,
                           heading=conf["name"])
            return
        if path in ("/about.txt", "/contact.txt"):
            conf = siteconf.load(home)
            text = [conf["name"], conf["tagline"], ""]
            if path == "/about.txt":
                text += conf["about"] + [""]
            text += _facts(conf)
            self._send("\n".join(x for x in text if x is not None).strip() + "\n", ctype="text/plain; charset=utf-8")
            return
        if path == "/contact":
            conf = siteconf.load(home)
            facts = _facts(conf)
            if facts:
                rows = []
                for x in facts:
                    esc = html.escape(x)
                    if conf["contact"] and x == "Contact: " + conf["contact"]:
                        esc = "Contact: <a href='mailto:%s'>%s</a>" % (html.escape(conf["contact"]), html.escape(conf["contact"]))
                    elif conf["founder_link"] and x.startswith("Founder: "):
                        esc = "Founder: <a href='%s'>%s</a>" % (html.escape(conf["founder_link"]), html.escape(conf["founder"]))
                    rows.append("<p>%s</p>" % esc)
                self._html("Contact " + conf["name"], "<h2>Contact</h2>" + "".join(rows),
                           desc="Who runs %s and how to reach them." % html.escape(conf["name"]), heading=conf["name"])
                return
        if path in ("/hardware", "/software", "/about"):
            conf = siteconf.load(home)
            name = conf["name"]
            if path == "/hardware" and conf["hardware"]:
                self._html(name + " hardware", "<h2>Hardware</h2>" + _paragraphs(conf["hardware"]),
                           desc=conf["hardware_description"], heading=name)
                return
            if path == "/software":
                self._html(name + " software", "<h2>Software</h2>" + _paragraphs([conf["software_text"]]) +
                           "<p><a href='/#software'>Try it in your browser</a><br>"
                           "<a href='https://github.com/jbiain/alternet'>Source on GitHub</a><br>"
                           "<a href='/bbs'>Known sites</a></p>",
                           desc=conf["software_description"], heading=name)
                return
            if path == "/about":
                parts = ["<h2>About</h2>"]
                if conf["tagline"]:
                    parts.append("<p><b>%s</b></p>" % html.escape(conf["tagline"]))
                parts.append(_paragraphs(conf["about"]))
                if conf["contact"]:
                    mail = html.escape(conf["contact"])
                    parts.append("<p>Contact: <a href='mailto:%s'>%s</a></p>" % (mail, mail))
                if conf["legal"]:
                    parts.append("<p class='foot'>%s</p>" % "<br>".join(html.escape(x) for x in conf["legal"]))
                self._html("About " + name, "".join(parts), desc=conf["about_description"], heading=name)
                return
        if path == "/directory":
            sess = self.server.session
            rows, unlisted = [], 0
            if sess is not None:
                for sid, holders in sorted(sess.listener.seen.items()):
                    if store.is_private(sid):
                        continue
                    body = store.info(sid)
                    if not body or not body.get("listed"):
                        # Not opted in (`alternet publish --list`), or not yet verified by this gateway -
                        # either way, not shown. See docs/007: discovery should never be automatic/unasked.
                        unlisted += 1
                        continue
                    best_addr = max(holders.items(), key=lambda kv: kv[1][1])[0].hex()
                    rows.append('<a class="menu-item" href="/s/%s@%s/"><b>%s</b> <span class="desc">%s - '
                                'v%d</span></a>' % (sid, best_addr, sid, html.escape(body["name"]), body["version"]))
            note = ("<p class='id'>Only sites the owner published with <code>--list</code> appear here - "
                    "nothing is surfaced without being asked. %s</p>"
                    % ("(%d other site id(s) were seen but are not listed.)" % unlisted if unlisted else ""))
            body_html = ("<h2>Listed sites</h2>" + note +
                        ("\n".join(rows) or "<p class='id'>(none listed yet)</p>"))
            self._html("Directory", body_html)
            return
        if path in ("/", "/bbs"):
            q = urllib.parse.parse_qs(query)
            ref = (q.get("site", [""])[0]).strip()
            if ref:
                self.send_response(302)
                self.send_header("Location", "/s/" + urllib.parse.quote(ref, safe="@") + "/")
                self.end_headers()
                return
            form = ('<form action="/bbs" method="get" style="margin-bottom:1.5em">'
                    '<input name="site" placeholder="site id, or id@address" size=44>'
                    '<button type="submit">Open</button></form>')
            install = ('<h2>Run your own node</h2>'
                       '<pre>curl -fsSL %s/install.sh | sh</pre>'
                       '<p class="id">Reading here needs nothing installed. Running a node (publish, replicate, '
                       'hold a copy) needs the <code>alternet</code> command - one line above.</p>'
                       % html.escape(self._base()))
            self._html("Alternet", "%s<h2>Sites on this node</h2>%s"
                       "<p class='id'>Any site id works above, even one this node has never seen - "
                       "it is fetched from the network and verified first.</p>%s" % (form, _nav(store, home), install))
            return
        if path.startswith("/s/"):
            rest = urllib.parse.unquote(path[3:])
            ref, _, sub = rest.partition("/")
            site, _, addr = ref.partition("@")
            if len(site) != 32 and not store.resolve(site):      # a readable name: petname or followed directory
                from .cli import _expand, NameChanged
                try:
                    named = _expand(home, ref)
                except NameChanged as e:
                    self._html("Name changed", "<h1>Name changed</h1><p>%s</p>" % html.escape(str(e)), 409)
                    return
                if named != ref:
                    self.send_response(302)
                    self.send_header("Location", "/s/" + urllib.parse.quote(named, safe="@") + "/" + sub + ("?" + query if query else ""))
                    self.end_headers()
                    return
            sid = store.resolve(site) or site
            body = store.info(sid) if len(sid) == 32 else None
            if (not body or store.missing(body)) and len(sid) == 32 and self.server.session is not None:
                from . import net
                if self.server.fetch_slots.acquire(blocking=False):
                    try:
                        status, body = net.fetch(home, sid, wait=15, hint=addr or None, session=self.server.session)
                    finally:
                        self.server.fetch_slots.release()
                else:
                    # Too many on-demand fetches in flight already: each one can block a thread for up to
                    # 15s, and ThreadingHTTPServer makes one thread per request with no cap of its own -
                    # without this, a burst of requests for distinct unknown site ids could pile up
                    # unboundedly. Fail fast instead of adding to the pile.
                    self._html("Busy", "<h1>Busy</h1><p>Too many lookups in progress; try again shortly.</p>", 503)
                    return
            body = store.info(sid)
            if not body or store.is_private(sid):
                self._html("Not found", "<h1>Not found</h1>"
                           "<p>No public site with that id was found (checked locally and on the network).</p>", 404)
                return
            page = sub or ("index.md" if "index.md" in body["files"] else sorted(body["files"])[0])
            if page.endswith("/") or page == "":
                page = "index.md" if "index.md" in body["files"] else sorted(body["files"])[0]
            if page not in body["files"]:
                self._html("Not found", "<h1>Not found</h1><p>No page %r in this site.</p>" % html.escape(page), 404)
                return
            try:
                data = store.read(sid, page)
            except ValueError:
                self._html("Incomplete", "<h1>Incomplete</h1><p>This site is not fully replicated here yet.</p>", 503)
                return
            if page.endswith(PAGE_EXTS) and "format=json" in query:       # for the in-page reader of the terminal
                self._send(json.dumps({"site": sid, "version": body["version"], "page": page,
                                       "pages": sorted(p for p in body["files"] if p.endswith(PAGE_EXTS)),
                                       "text": data.decode("utf-8", "replace")[:200000]}),
                           ctype="application/json", csp=FILE_CSP)
                return
            if page.endswith(PAGE_EXTS):
                pages = "".join('<li><a href="/s/%s/%s">%s</a></li>' % (sid, p, html.escape(p))
                                 for p in sorted(body["files"]))
                text = data.decode("utf-8", "replace")
                content = _render_md(text, sid) if page.endswith(".md") else "<pre>%s</pre>" % html.escape(text)
                self._html(page, "<p class='id'>site %s · version %d</p><ul>%s</ul>%s" %
                           (sid, body["version"], pages, content))
            else:
                ctype = mimetypes.guess_type(page)[0] or "application/octet-stream"
                self._send(data, ctype=ctype, csp=FILE_CSP)
            return
        self._html("Not found", "<h1>Not found</h1>", 404)


class _Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def serve(home, port=4280, bind="127.0.0.1", relay_hint=None, with_network=True):
    """Blocking. Serves public sites already stored in `home`'s Store, and (if `with_network`) fetches and
    verifies any other public site id on demand - a gate to the whole network, not just this node's store.
    One Reticulum Session is created for the life of the server (Reticulum allows only one per process)."""
    srv = _Server((bind, port), Handler)
    srv.store, srv.home, srv.relay_hint = home.store(), home, relay_hint
    srv.session = None
    srv.fetch_slots = threading.Semaphore(8)  # cap concurrent on-demand network fetches; see do_GET
    if with_network:
        try:
            from . import net
            srv.session = net.Session(home)
            # Serving requests alone never tells the network a path to this destination exists - peers
            # (and relays) only learn one from an announce. Without this, every "fetch from this gateway's
            # node address" times out even though the gateway is up and the relay link is connected.
            t = threading.Thread(target=_announce_loop, args=(srv.session,), daemon=True)
            t.start()
        except SystemExit:
            pass  # Reticulum not installed: gateway still serves whatever is already stored locally
    return srv


def _announce_loop(session):
    from . import net
    start, burst = time.time(), list(net.ANNOUNCE_BURST)
    last = 0.0
    while True:
        now = time.time()
        if burst and now - start >= burst[0]:
            burst.pop(0)
            session.announce()
            last = now
        elif not burst and now - last >= 1800:
            session.announce()
            last = now
        time.sleep(1)


def run(home, port=4280, bind="127.0.0.1", relay_hint=None):
    srv = serve(home, port, bind, relay_hint, with_network=True)
    print("gateway listening on http://%s:%d/  (read-only; any public site id works, fetched+verified on "
          "demand; Ctrl-C to stop)" % (bind if bind != "0.0.0.0" else "<this device's address>", port))
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.shutdown()
