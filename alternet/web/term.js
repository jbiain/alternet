(function () {
  var screenEl = document.getElementById("screen"), status = document.getElementById("status");
  var apps = [], SITE = {};
  try { apps = JSON.parse(document.getElementById("apps").textContent) || []; } catch (e) {}
  try { SITE = JSON.parse(document.getElementById("site").textContent) || {}; } catch (e) {}   // who runs this gate
  var NAME = SITE.name || "Alternet", ABOUT = SITE.about || [], LEGAL = SITE.legal || [], HARDWARE = SITE.hardware || [];
  var touch = matchMedia("(pointer: coarse)").matches, cols, rows, font;
  function size() {
    font = innerWidth < 600 ? 12 : 15;
    cols = Math.max(40, Math.min(200, Math.floor((innerWidth - 16) / (font * 0.62))));
    rows = Math.max(12, Math.min(60, Math.floor((innerHeight - (touch ? 150 : 70)) / (font * 1.2))));
  }
  size();
  var holder = document.getElementById("term");
  var term = new Terminal({cols: cols, rows: rows, cursorBlink: true, fontFamily: "Menlo, Consolas, monospace", fontSize: font, fontWeight: "bold", scrollback: 2000,
    // black on white; apps that pick their own colors stay readable through the contrast floor
    minimumContrastRatio: 4.5, theme: {background: "#ffffff", foreground: "#000000", cursor: "#000000", cursorAccent: "#ffffff",
      selection: "rgba(0,0,0,0.25)", selectionBackground: "rgba(0,0,0,0.25)"}});
  term.open(holder); if (!touch) term.focus();
  var enc = new TextEncoder(), ws = null, mode = "menu", sel = 0, note = "", typed = "", rowItem = {}, ctrl = false, ctrlKey = null, splash = null;
  var GITHUB = "https://github.com/jbiain/alternet";
  var PAGES = {
    about: [].concat(SITE.tagline || [], ABOUT, LEGAL),
    contact: [].concat(SITE.contact ? ["Contact: " + SITE.contact] : [], SITE.founder ? ["Founder: " + SITE.founder + (SITE.founder_link ? " (" + SITE.founder_link + ")" : "")] : [],
                       LEGAL, SITE.related || [])
  };
  if (SITE.how && SITE.how.length) PAGES.how = SITE.how;
  if (HARDWARE.length) PAGES.hardware = HARDWARE;
  function entry(label, desc, run, head) { return {label: label, desc: desc, run: run, head: head}; }
  function link(url) { return function () { location.href = url; }; }
  function ask() { mode = "input"; typed = ""; draw(); term.focus(); }
  var software = apps.map(function (a, i) { return entry(a.name, a.desc, function () { connect(a.address); }, i ? undefined : "Sandboxed apps: try one now"); });
  software.push(
    entry("get Alternet", "install it on your own computer", function () { note = "Run this in a terminal:  curl -fsSL " + location.origin + "/install.sh | sh"; draw(); }, "Join in"),
    entry("all sites", "the list of sites this gate holds", link("/bbs")),
    entry("source on GitHub", GITHUB.replace("https://", ""), link(GITHUB)),
    entry("for AI agents", "plain-text description", link("/llms.txt")),
    entry("< back", "", function () { go("home"); }, " "));
  var MENUS = {
    home: [
      SITE.lab ? entry("browser lab", "a Linux computer in this tab: desktop browser, about 40 MB to start", link("/lab/"), "Try it now. Nothing to install.") : null,
      entry("sandboxed apps", "chat, files and more, running on this gate", function () { go("software"); }, SITE.lab ? undefined : "Try it now. Nothing to install."),
      entry("search or open...", "a site name or address, or an app", ask),
      entry("browse", "read signed sites published on Alternet", function () { loadSite("bbs", "", false); })
    ],
    software: software
  };
  if (PAGES.how) MENUS.home.push(entry("how it works", "what this is, and why a Linux kernel", function () { go("how"); }, "Learn more"));
  if (SITE.own_site) MENUS.home.push(entry(NAME + " on Alternet", "this company as a signed site, read over Alternet", function () { loadSite(SITE.own_site, "", false); }));
  MENUS.home.push(entry("about", SITE.about_blurb || "", function () { go("about"); }, NAME));
  if (PAGES.hardware) MENUS.home.push(entry("hardware", SITE.hardware_blurb || "", function () { go("hardware"); }));
  if (PAGES.contact.length) MENUS.home.push(entry("contact", SITE.contact || "who runs this gate", function () { go("contact"); }));
  MENUS.home = MENUS.home.filter(Boolean);
  var view = "home", items = MENUS.home;
  function show(name) {
    if (!MENUS[name] && !PAGES[name]) name = "home";
    var from = view; view = name; note = "";
    if (MENUS[name]) {
      items = MENUS[name]; mode = "menu"; sel = 0;
      if (name === "home") items.forEach(function (it, i) { if (it.label === from) sel = i; });
    } else mode = "page";
    if (touch) term.blur();
    draw();
  }
  function go(name) { history.pushState(null, "", name === "home" ? "/" : "/#" + name); show(name); }
  addEventListener("popstate", function () { if (mode !== "session") show(location.hash.slice(1)); });

  function wrap(text, width) {
    var lines = [""];
    String(text).split(" ").forEach(function (word) {
      var last = lines[lines.length - 1];
      if (last && (last + " " + word).length > width) lines.push(word.slice(0, width));
      else lines[lines.length - 1] = last ? last + " " + word : word.slice(0, width);
    });
    return lines;
  }
  // Nothing drawn may carry control characters: they would be obeyed as terminal commands.
  function clean(s) { return String(s).replace(/[\x00-\x1f\x7f-\x9f\u2028\u2029\u202a-\u202e\u2066-\u2069]/g, ""); }
  function pad(s, n) { s = String(s); return s.length >= n ? s.slice(0, n) : s + new Array(n - s.length + 1).join(" "); }
  function draw() {
    var w = Math.max(30, Math.min(cols - 2, 92)), inner = w - 2, narrow = inner < 88, out = "\x1b[2J\x1b[3J\x1b[H\x1b[?25l\r\n", n = 1;
    rowItem = {};
    function row(t) { out += t + "\r\n"; n++; }
    function linesSoFar() { return n; }
    function line(t, style) { row(" \u2502" + (style || "") + pad(clean(t), inner) + "\x1b[0m\u2502"); }
    function text(t, style) { wrap(t, inner - 4).forEach(function (l) { line("  " + l, style); }); }
    var bar = new Array(inner + 1).join("\u2500");
    row(" \u250c" + bar + "\u2510");
    text(view === "home" ? NAME : NAME + "  /  " + (view === "software" ? "ALTERNET" : view === "read" ? "BROWSE" : view === "how" ? "HOW IT WORKS" : view.toUpperCase()), "\x1b[1m");
    if (view === "home" && SITE.tagline) text(SITE.tagline);
    if (view === "home" && SITE.intro) text(SITE.intro, "\x1b[90m");
    row(" \u251c" + bar + "\u2524");
    if (note) { line(""); text(note, "\x1b[1m"); }
    line("");
    if (mode === "input") {
      line("  Address:", "\x1b[90m"); line("  " + typed.slice(-(inner - 4)) + "_"); line("");
      text("Enter connects, Esc goes back", "\x1b[90m");
    } else if (mode === "loading") {
      line("  Please wait...", "\x1b[90m"); line("");
    } else if (mode === "read") {
      drawReader(row, line, text, inner, linesSoFar);
    } else if (mode === "page") {
      PAGES[view].forEach(function (t, i) { if (i) line(""); text(t); });
      line(""); text(touch ? "Tap to go back" : "Enter or Esc goes back", "\x1b[90m");
    } else {
      items.forEach(function (it, i) {
        if (it.head) { if (i) line(""); text(it.head, "\x1b[90m"); }
        var on = i === sel, style = on ? "\x1b[48;5;16;38;5;231m" : "", mark = on ? " > " : "   ";
        rowItem[n] = i;
        if (narrow) {
          line(mark + it.label, style);
          if (it.desc) wrap(it.desc, inner - 6).forEach(function (l) { rowItem[n] = i; line("     " + l, on ? style : "\x1b[90m"); });
        } else line(mark + pad(it.label, 20) + it.desc.slice(0, inner - 24), style);
      });
      line("");
    }
    row(" \u2514" + bar + "\u2518");
    out += "\r\n \x1b[90m" + (mode !== "menu" ? "" : touch ? "tap an entry to open it" : "up/down move, Enter or click opens" + (view === "home" ? "" : ", Esc goes back")) + "\x1b[0m";
    term.write(out, function () {
      if (mode !== "menu" && mode !== "read") return;
      var top = null, bottom = null;                         // keep the selected entry on screen when the menu is taller
      Object.keys(rowItem).forEach(function (k) { if (rowItem[k] === sel) { if (top === null) top = +k; bottom = +k; } });
      var view = term.buffer.active.viewportY;
      if (sel === 0) term.scrollToTop();
      else if (top !== null && top < view) term.scrollToLine(top);
      else if (bottom !== null && bottom >= view + term.rows) term.scrollToLine(bottom - term.rows + 1);
      else term.scrollToLine(view);
    });
  }

  function connect(target) {
    mode = "session"; note = ""; status.textContent = "connecting...";
    term.reset(); term.write("\x1b[?25h"); term.focus();
    history.replaceState(null, "", "/?open=" + encodeURIComponent(target));
    var got = false, opened = Date.now();
    ws = new WebSocket((location.protocol === "https:" ? "wss://" : "ws://") + location.host +
                       "/terminal/ws?open=" + encodeURIComponent(target) + "&cols=" + cols + "&rows=" + rows);
    ws.binaryType = "arraybuffer";
    ws.onopen = function () { status.textContent = "connected through this gateway"; };
    ws.onmessage = function (e) { got = true; term.write(new Uint8Array(e.data)); };
    ws.onclose = function () {
      var secs = (Date.now() - opened) / 1000;
      note = !got ? "Could not start that session (host unreachable, or the gateway is full). Try again."
        : secs >= 890 ? "Session timed out after a period of inactivity." : "Session ended.";
      var ended = note;
      ws = null; status.textContent = ""; history.replaceState(null, "", "/#software");
      setCtrl(false); term.reset(); fit(); view = "home"; show("software"); note = ended; draw();
    };
  }


  // In-page reader: opens a site (name, id or id@address) through this gate and shows its pages as a menu you can follow.
  var R = null, trail = [];
  function loadSite(ref, page, back) {
    var from = mode;
    mode = "loading"; note = "Looking up " + clean(ref) + " on the network (this can take a few seconds)..."; draw();
    fetch("/s/" + encodeURIComponent(ref).replace(/%40/g, "@") + "/" + (page ? encodeURIComponent(page) : "") + "?format=json", {credentials: "omit"})
      .then(function (r) { if (!r.ok) throw new Error(String(r.status)); return r.json(); })
      .then(function (j) {
        if (!back && R) trail.push({ref: R.ref, page: R.page});
        R = buildReader(ref, j); sel = 0; mode = "read"; note = ""; view = "read"; draw();
      }, function (err) {
        if (from === "input" && !page) { connect(ref); return; }     // not a site: maybe a terminal app address
        if (R && (from === "read" || from === "input")) mode = "read";
        else { mode = "menu"; view = from === "menu" && view === "home" ? "home" : "software"; items = MENUS[view]; }
        note = "Could not open that: " + clean(err.message === "404" ? "no public site or page with that name was found" : "the gate could not reach it") + ".";
        draw();
      });
  }
  function buildReader(ref, j) {
    var links = [], rowsOut = [];
    String(j.text).replace(/\r/g, "").split("\n").forEach(function (src) {
      var chars = [], who = [], last = 0, m, re = /\[([^\]]+)\]\(([^)\s]+)\)/g;
      function put(t, id) { for (var i = 0; i < t.length; i++) { chars.push(t[i]); who.push(id); } }
      var plain = src.replace(/\)\s{2,}-/, ") -").replace(/^#+\s*/, "").replace(/`([^`]+)`/g, "$1");
      var head = /^#/.test(src);
      src = plain;
      while ((m = re.exec(src))) {
        put(src.slice(last, m.index), -1);
        links.push({label: m[1], target: m[2]}); put(m[1], links.length - 1); last = m.index + m[0].length;
      }
      put(src.slice(last), -1);
      rowsOut.push({chars: chars, who: who, head: head});
    });
    j.pages.forEach(function (pg, i) {
      if (i === 0) rowsOut.push({chars: [], who: [], head: false}, {chars: "Pages in this site:".split(""), who: "Pages in this site:".split("").map(function () { return -1; }), head: true});
      links.push({label: pg, target: pg});
      rowsOut.push({chars: ("  " + pg).split(""), who: [-1, -1].concat(pg.split("").map(function () { return links.length - 1; })), head: false});
    });
    return {ref: ref, site: j.site, version: j.version, page: j.page, rows: rowsOut, links: links};
  }
  function follow(l) {
    var t = l.target;
    if (/^https?:\/\//i.test(t)) { window.open(t, "_blank", "noopener,noreferrer"); return; }
    var m = /^\/s\/([^\/?#]+)\/?([^?#]*)$/.exec(t);
    if (m) { loadSite(decodeURIComponent(m[1]), decodeURIComponent(m[2])); return; }
    if (t.charAt(0) === "/" || t.charAt(0) === "#" || /^[a-z][a-z0-9+.-]*:/i.test(t)) { note = "That link leaves Alternet and is not opened here."; draw(); return; }
    loadSite(R.ref, t);
  }
  function drawReader(row, line, text, inner, linesSoFar) {
    var width = inner - 4;
    text(clean(R.ref.length > 40 ? R.site : R.ref) + "  -  " + clean(R.page) + "  (site " + R.site + ", v" + R.version + ")", "\x1b[90m");
    line("");
    R.rows.forEach(function (r) {
      if (!r.chars.length) { line(""); return; }
      var start = 0;
      while (start < r.chars.length) {
        var end = Math.min(r.chars.length, start + width);
        if (end < r.chars.length) { for (var k = end; k > start + 8; k--) if (r.chars[k - 1] === " ") { end = k; break; } }
        var out = "", shown = 0, ids = {};
        for (var i = start; i < end; i++) {
          var id = r.who[i], ch = r.chars[i];
          var st = id < 0 ? (r.head ? "\x1b[1m" : "") : id === sel ? "\x1b[48;5;16;38;5;231m" : "\x1b[4;34m";
          out += (st ? st + clean(ch) + "\x1b[0m" : clean(ch)); shown++;
          if (id >= 0) ids[id] = 1;
        }
        var firstId = Object.keys(ids)[0];
        if (firstId !== undefined) rowItem[linesSoFar()] = +firstId;
        row(" │  " + out + new Array(Math.max(0, inner - 2 - shown) + 1).join(" ") + "\x1b[0m│");
        start = end;
      }
    });
    line("");
    text(touch ? "Tap a link. Back button or Esc to go back." : "Up/down choose a link, Enter opens it, b goes back, g opens another address, Esc leaves", "\x1b[90m");
  }

  function toMenu() { if (mode === "input") { if (R) { mode = "read"; draw(); } else show(view); } else go("home"); }
  function input(d) {
    if (splash) { dismiss(); return; }
    if (ctrl && d.length === 1) { var c = d.toUpperCase().charCodeAt(0); if (c >= 64 && c <= 95) d = String.fromCharCode(c - 64); setCtrl(false); }
    if (mode === "session") { if (ws && ws.readyState === 1) ws.send(enc.encode(d)); return; }
    if (mode === "loading") return;
    if (mode === "read") {
      var n = R.links.length;
      if (d === "\x1b" || d === "q") { R = null; trail = []; view = "home"; items = MENUS.home; sel = 0; mode = "menu"; note = ""; history.replaceState(null, "", "/"); draw(); }
      else if (d === "b" || d === "\x7f" || d === "\x1b[D") { var t = trail.pop(); if (t) loadSite(t.ref, t.page, true); }
      else if (d === "g") { mode = "input"; typed = ""; draw(); term.focus(); }
      else if (n && (d === "\x1b[B" || d === "\x1bOB" || d === "j" || d === "\t")) { sel = (sel + 1) % n; draw(); }
      else if (n && (d === "\x1b[A" || d === "\x1bOA" || d === "k")) { sel = (sel + n - 1) % n; draw(); }
      else if (n && (d === "\r" || d === " " || d === "\x1b[C")) follow(R.links[sel]);
      return;
    }
    if (mode === "page") { if (d === "\r" || d === " " || d === "\x1b" || d === "q") toMenu(); return; }
    if (mode === "input") {
      if (d === "\x1b") toMenu();
      else if (d === "\r") { var v = typed.trim(); if (v) loadSite(v, "", false); }
      else if (d === "\x7f") { typed = typed.slice(0, -1); draw(); }
      else if (d.charCodeAt(0) >= 32) { typed += d.replace(/[\x00-\x1f\x7f]/g, ""); draw(); }
      return;
    }
    note = "";
    if ((d === "\x1b" || d === "q") && view !== "home") { go("home"); return; }
    if (d === "\x1b[A" || d === "\x1bOA" || d === "k") sel = (sel + items.length - 1) % items.length;
    else if (d === "\x1b[B" || d === "\x1bOB" || d === "j") sel = (sel + 1) % items.length;
    else if (/^[1-9]$/.test(d) && items[+d - 1]) sel = +d - 1;
    else if (d === "\r" || d === " ") { items[sel].run(); return; }
    else return;
    draw();
  }
  term.onData(input);

  // Tap or click: open the entry under the finger. Swipe: scroll.
  var start = null, lastY = 0, moved = false, carry = 0;
  holder.addEventListener("pointerdown", function (e) { start = {x: e.clientX, y: e.clientY}; moved = false; lastY = e.clientY; carry = 0; }, true);
  holder.addEventListener("pointermove", function (e) {
    if (!start) return;
    if (Math.abs(e.clientX - start.x) + Math.abs(e.clientY - start.y) > 10) moved = true;
  }, true);
  holder.addEventListener("pointerup", function (e) {
    if (!start) return;
    start = null;
    if (moved || mode === "session") return;
    if (mode === "page") { toMenu(); return; }
    if (mode === "loading") return;
    if (mode === "read") {
      var rr = holder.querySelector(".xterm-screen").getBoundingClientRect();
      var li = rowItem[Math.floor((e.clientY - rr.top) / (rr.height / term.rows)) + term.buffer.active.viewportY];
      if (li !== undefined) { sel = li; draw(); follow(R.links[li]); }
      return;
    }
    if (mode === "input") { term.focus(); return; }
    var r = holder.querySelector(".xterm-screen").getBoundingClientRect();
    var i = rowItem[Math.floor((e.clientY - r.top) / (r.height / term.rows)) + term.buffer.active.viewportY];
    if (i === undefined) { if (touch) term.blur(); return; }
    sel = i; note = "";
    if (touch) term.blur();
    draw(); items[i].run();
  }, true);
  holder.addEventListener("pointercancel", function () { start = null; }, true);
  holder.addEventListener("touchstart", function (e) { lastY = e.touches[0].clientY; carry = 0; moved = false; }, {capture: true, passive: true});
  holder.addEventListener("touchmove", function (e) {
    var y = e.touches[0].clientY, h = font * 1.2;
    carry += lastY - y; lastY = y;
    var lines = carry > 0 ? Math.floor(carry / h) : Math.ceil(carry / h);
    if (lines) { term.scrollLines(lines); carry -= lines * h; moved = true; }
    e.preventDefault(); e.stopPropagation();
  }, {capture: true, passive: false});
  // A tap on the menu must not raise the on-screen keyboard.
  ["touchend", "mousedown", "click"].forEach(function (type) {
    holder.addEventListener(type, function (e) {
      if (touch && (mode === "menu" || mode === "page" || mode === "read")) { e.preventDefault(); e.stopPropagation(); }
    }, {capture: true, passive: false});
  });

  // Key bar for touch screens: the keys a phone keyboard lacks.
  function arrow(c) { return function () { input((term.modes.applicationCursorKeysMode && mode === "session" ? "\x1bO" : "\x1b[") + c); }; }
  function send(d) { return function () { input(d); }; }
  function setCtrl(on) { ctrl = on; if (ctrlKey) ctrlKey.className = on ? "on" : ""; }
  if (touch) {
    var bar = document.getElementById("keys");
    [["Menu", function () { if (mode === "session" && ws) ws.close(); else toMenu(); }],
     ["Esc", send("\x1b")], ["Tab", send("\t")], ["Ctrl", function () { setCtrl(!ctrl); }],
     ["Kbd", function () { term.focus(); }],
     ["\u2190", arrow("D")], ["\u2191", arrow("A")], ["\u2193", arrow("B")], ["\u2192", arrow("C")], ["Enter", send("\r")]
    ].forEach(function (k) {
      var b = document.createElement("button");
      b.type = "button"; b.textContent = k[0];
      b.addEventListener("pointerdown", function (e) { e.preventDefault(); });          // keep the keyboard up
      b.addEventListener("click", k[1]);
      if (k[0] === "Ctrl") ctrlKey = b;
      bar.appendChild(b);
    });
    bar.style.display = "grid";
    if (window.visualViewport) {                      // stay above the on-screen keyboard
      var place = function () { var v = window.visualViewport; bar.style.bottom = Math.max(0, innerHeight - v.height - v.offsetTop) + "px"; };
      visualViewport.addEventListener("resize", place); visualViewport.addEventListener("scroll", place);
    }
  }

  // Redraw the menu after a rotation or window resize (a running app keeps its size).
  function fit() { size(); if (term.options.fontSize !== font) term.options.fontSize = font; if (term.cols !== cols || term.rows !== rows) term.resize(cols, rows); }
  var width = innerWidth;
  addEventListener("resize", function () {
    if (mode === "session" || (touch && innerWidth === width)) return;     // the keyboard opening changes only the height
    width = innerWidth; fit(); draw();
  });

  // Splash screen: shown on the first arrival in this tab, gone after a moment or on any key or tap.
  function dismiss() {
    if (!splash) return;
    var el = splash; splash = null;
    el.style.opacity = "0";
    setTimeout(function () { el.remove(); }, 400);
  }
  var open = new URLSearchParams(location.search).get("open"), seen = false;
  try { seen = sessionStorage.getItem("alternet-splash") === "1"; sessionStorage.setItem("alternet-splash", "1"); } catch (e) {}
  if (SITE.splash && !open && !location.hash && !seen) {
    splash = document.createElement("div");
    splash.id = "splash"; splash.textContent = SITE.splash;
    splash.addEventListener("click", dismiss);
    document.body.appendChild(splash);
    setTimeout(dismiss, 1800);
  }
  if (open) connect(open); else show(location.hash.slice(1));
})();
