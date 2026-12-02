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
    about: [].concat(SITE.tagline || [], ABOUT, SITE.contact ? ["Contact: " + SITE.contact] : [], LEGAL)
  };
  if (HARDWARE.length) PAGES.hardware = HARDWARE;
  function entry(label, desc, run, head) { return {label: label, desc: desc, run: run, head: head}; }
  function link(url) { return function () { location.href = url; }; }
  var software = [
    entry("browse", "sites and apps people have published on Alternet", link("/bbs"), "Alternet - the network behind this gate"),
    SITE.lab ? entry("browser lab", "a whole Linux computer in this page, on the network", link("/lab/")) : null,
    entry("open an address...", "type a name or address to visit it", function () { mode = "input"; typed = ""; draw(); term.focus(); })
  ].concat(apps.map(function (a, i) { return entry(a.name, a.desc, function () { connect(a.address); }, i ? undefined : "Try an app now"); }));
  software.push(
    entry("get Alternet", "install it on your own computer", function () { note = "Run this in a terminal:  curl -fsSL " + location.origin + "/install.sh | sh"; draw(); }, "Join in"),
    entry("source on GitHub", GITHUB.replace("https://", ""), link(GITHUB)),
    entry("for AI agents", "plain-text description", link("/llms.txt")),
    entry("< back", "", function () { go("home"); }, " "));
  software = software.filter(Boolean);
  var MENUS = {
    home: [entry("Alternet", "the other internet: browse it, try it, join it", function () { go("software"); })],
    software: software
  };
  if (PAGES.hardware) MENUS.home.push(entry("hardware", SITE.hardware_blurb || "", function () { go("hardware"); }));
  MENUS.home.push(entry("about", SITE.about_blurb || "", function () { go("about"); }));
  if (SITE.contact) MENUS.home.push(entry("contact", SITE.contact, link("mailto:" + SITE.contact)));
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
    function line(t, style) { row(" \u2502" + (style || "") + pad(clean(t), inner) + "\x1b[0m\u2502"); }
    function text(t, style) { wrap(t, inner - 4).forEach(function (l) { line("  " + l, style); }); }
    var bar = new Array(inner + 1).join("\u2500");
    row(" \u250c" + bar + "\u2510");
    text(view === "home" ? NAME : NAME + "  /  " + (view === "software" ? "ALTERNET" : view.toUpperCase()), "\x1b[1m");
    if (view === "home" && SITE.tagline) text(SITE.tagline);
    row(" \u251c" + bar + "\u2524");
    if (note) { line(""); text(note, "\x1b[1m"); }
    line("");
    if (mode === "input") {
      line("  Address:", "\x1b[90m"); line("  " + typed.slice(-(inner - 4)) + "_"); line("");
      text("Enter connects, Esc goes back", "\x1b[90m");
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
      if (mode !== "menu") return;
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

  function toMenu() { if (mode === "input") show(view); else go("home"); }
  function input(d) {
    if (splash) { dismiss(); return; }
    if (ctrl && d.length === 1) { var c = d.toUpperCase().charCodeAt(0); if (c >= 64 && c <= 95) d = String.fromCharCode(c - 64); setCtrl(false); }
    if (mode === "session") { if (ws && ws.readyState === 1) ws.send(enc.encode(d)); return; }
    if (mode === "page") { if (d === "\r" || d === " " || d === "\x1b" || d === "q") toMenu(); return; }
    if (mode === "input") {
      if (d === "\x1b") toMenu();
      else if (d === "\r") { var v = typed.trim(); if (v) connect(v); }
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
      if (touch && (mode === "menu" || mode === "page")) { e.preventDefault(); e.stopPropagation(); }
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
