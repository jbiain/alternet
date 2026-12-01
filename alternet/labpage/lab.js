// Runs a saved Linux machine (unkernel) in this tab. Its only network route is a pipe to the Alternet relay.
import { createKernel, decodeSnapshot, checkSupport, openDistroDisk } from "./pkg/web.mjs";
// The address below is only a label that the saved machine dials (see preload.py): the pipe at /lab/relay always ends
// at the relay next to whichever server sent this page, so it stays the same on every server.
const RELAY = { host: "178.128.165.25", port: 4242 }, MEM = 192;
const asked = new URLSearchParams(location.search).get("open") || "";      // ?open=ADDRESS skips the first menu
const $ = (id) => document.getElementById(id), say = (t) => { $("status").textContent = t; };
window.lab = { times: {}, output: "", mode: "idle" };
if (location.host) $("host").textContent = location.host;

// The server's own name for itself (its site.json). Without one the page calls itself Alternet.
const siteName = fetch("site.json").then((r) => (r.ok ? r.json() : {})).then((c) => (typeof c.name === "string" && c.name.trim()) || "Alternet",
  () => "Alternet").then((name) => { document.title = name + " lab"; return name; });

function relayBackend() {
  return {
    async lookup(name) { if (name === RELAY.host) return [name]; throw new Error("only the relay is reachable"); },
    connect(addr, ev) {
      if (addr.host !== RELAY.host || addr.port !== RELAY.port) {
        queueMicrotask(() => ev.onClose(new Error("only the relay is reachable")));
        return { write() {}, end() {}, destroy() {}, pause() {}, resume() {}, buffered: 0 };
      }
      const ws = new WebSocket((location.protocol === "https:" ? "wss://" : "ws://") + location.host + "/lab/relay");
      ws.binaryType = "arraybuffer";
      let queue = [], paused = false, done = false, held = [], timer = null;
      const close = (err) => { if (done) return; done = true; clearInterval(timer); ev.onClose(err); };
      ws.onopen = () => { queue.forEach((d) => ws.send(d)); queue = []; ev.onConnect(); };
      ws.onmessage = (e) => { const d = new Uint8Array(e.data); paused ? held.push(d) : ev.onData(d); };
      ws.onerror = () => close(new Error("relay pipe failed"));
      ws.onclose = () => { if (!done) { ev.onEnd(); close(null); } };
      return {
        write(d) {
          const copy = d.slice();                       // the caller may reuse its buffer
          ws.readyState === 1 ? ws.send(copy) : queue.push(copy);
          if (!timer) timer = setInterval(() => { if (!ws.bufferedAmount) { clearInterval(timer); timer = null; ev.onDrain(); } }, 20);
        },
        end() { ws.close(); },
        destroy() { done = true; clearInterval(timer); ws.close(); },
        pause() { paused = true; },
        resume() { paused = false; while (held.length && !paused) ev.onData(held.shift()); },
        get buffered() { return ws.bufferedAmount + queue.reduce((n, d) => n + d.length, 0); },
      };
    },
  };
}

async function download(url) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(url + ": " + r.status);
  const total = +r.headers.get("Content-Length") || 0;
  let got = 0;
  const count = new TransformStream({ transform(c, out) { got += c.length; say("downloading " + (got / 1e6).toFixed(0) + (total ? " of " + (total / 1e6).toFixed(0) : "") + " MB"); out.enqueue(c); } });
  return new Uint8Array(await new Response(r.body.pipeThrough(count).pipeThrough(new DecompressionStream("gzip"))).arrayBuffer());
}

async function start() {
  $("go").disabled = true;
  const t0 = performance.now(), mark = (n) => { window.lab.times[n] = (performance.now() - t0) / 1000; };
  try {
    const support = await checkSupport();
    if (!support.ok) throw new Error("this browser cannot run it: " + support.problems.join("; "));
    const apps = await (await fetch("apps.json")).json();
    const name = await siteName;
    const font = innerWidth < 600 ? 11 : 15;
    const cols = Math.max(40, Math.min(100, Math.floor((innerWidth - 16) / (font * 0.62)))), rows = Math.max(16, Math.min(40, Math.floor((innerHeight - 150) / (font * 1.2))));
    const term = new Terminal({ cols, rows, fontSize: font, fontWeight: "bold", fontFamily: "Menlo, Consolas, monospace", minimumContrastRatio: 4.5,
      theme: { background: "#ffffff", foreground: "#000000", cursor: "#000000", cursorAccent: "#ffffff" } });
    term.open($("term"));
    let restore = decodeSnapshot(await download("vm.snap.gz"));
    mark("downloaded"); say("starting Linux");
    // The saved machine marks its base image with the build server's file time. The browser's copy is the same image
    // (unkernel still checks its content identity), so only that host-specific mark is replaced.
    const distro = new URL("alpine.erofs", location.href).href;
    const mine = (await openDistroDisk(distro)).snapshotState(), saved = restore.disks[0];
    if (mine.identity !== saved.identity) throw new Error("the base image does not match the saved machine");
    saved.stamp = mine.stamp;
    const vm = await createKernel({ distro, net: relayBackend(), memoryMiB: MEM, cpus: 1, restore });
    restore = null;                                     // release the saved copy
    mark("restored"); $("go").hidden = true;

    const items = apps.map((a) => ({ label: a.name, desc: a.desc, command: "open " + a.address }));
    items.push({ label: "linux shell", desc: "the Linux running in this browser (no internet)", command: "shell" });
    items.push({ label: "back to the website", desc: location.host, href: "/" });
    let sel = 0, note = "", rowItem = {}, tail = "";
    const pad = (t, n) => (t.length >= n ? t.slice(0, n) : t + " ".repeat(n - t.length));
    const wrap = (t, n) => String(t).split(" ").reduce((l, w) => { const last = l[l.length - 1]; if (last && (last + " " + w).length > n) l.push(w); else l[l.length - 1] = last ? last + " " + w : w; return l; }, [""]);
    function draw() {
      const w = Math.max(30, Math.min(cols - 2, 92)), inner = w - 2, narrow = inner < 88;
      let out = "\x1b[2J\x1b[3J\x1b[H\x1b[?25l", n = 0;
      rowItem = {};
      const row = (t) => { out += t + "\r\n"; n++; };
      const line = (t, style) => row(" \u2502" + (style || "") + pad(t, inner) + "\x1b[0m\u2502");
      const bar = "\u2500".repeat(inner);
      row(" \u250c" + bar + "\u2510");
      line("  " + name.toUpperCase() + "  /  YOUR OWN NODE", "\x1b[1m"); line("  running in this browser");
      row(" \u251c" + bar + "\u2524");
      if (note) wrap(note, inner - 4).forEach((l) => line("  " + l, "\x1b[1m"));
      line("");
      items.forEach((it, i) => {
        const on = i === sel, style = on ? "\x1b[48;5;16;38;5;231m" : "", head = (on ? " > " : "   ");
        rowItem[n] = i;
        if (narrow) { line(head + it.label, style); wrap(it.desc, inner - 6).forEach((l) => { rowItem[n] = i; line("     " + l, on ? style : "\x1b[90m"); }); }
        else line(head + pad(it.label, 22) + it.desc.slice(0, inner - 26), style);
      });
      line("");
      row(" \u2514" + bar + "\u2518");
      out += "\x1b[90m tap or click an entry, or use up/down and Enter\x1b[0m";
      term.write(out, () => term.scrollToTop());
    }
    function menu(text) { window.lab.mode = "menu"; note = text || ""; $("menu").hidden = true; say("running on your device"); term.reset(); draw(); }
    function choose(i) {
      const it = items[i];
      if (!it) return;
      if (it.href) { location.href = it.href; return; }
      sel = i; window.lab.mode = it.command === "shell" ? "shell" : "app"; window.lab.output = ""; tail = "";
      term.reset(); $("menu").hidden = false; say(it.label);
      if (it.command === "shell") term.write("\x1b[90m'help' lists only the shell's own commands. 'busybox --list' shows the rest.\x1b[0m\r\n");
      vm.resize(cols, rows);                              // before the program reads the terminal size
      vm.write(it.command + "\n");
      term.focus();
    }
    function leave() {                                    // Ctrl-] or the Menu button
      if (window.lab.mode === "app") vm.write("\x1d");
      else if (window.lab.mode === "shell") vm.write("\x15exit\n");
    }
    $("menu").onclick = leave;

    const dec = new TextDecoder();
    vm.onOutput((bytes) => {
      if (window.lab.mode === "menu") return;
      const text = dec.decode(bytes, { stream: true });
      window.lab.output = (window.lab.output + text).slice(-20000);
      tail = (tail + text).slice(-4000);
      const end = tail.match(/\x1b\]777;y0x-ready;(\d+)\x07/);
      if (!window.lab.times.app && (tail.includes("Shared room") || tail.includes("\x1b["))) mark("app");
      term.write(bytes, () => {
        if (!end || window.lab.mode === "menu") return;
        const errors = tail.match(/alternet: [^\r\n]+/g);
        menu(+end[1] && errors ? errors[errors.length - 1] : "");
      });
    });
    term.onData((d) => {
      if (window.lab.mode === "menu") {
        if (d === "\x1b[A" || d === "k") sel = (sel + items.length - 1) % items.length;
        else if (d === "\x1b[B" || d === "j") sel = (sel + 1) % items.length;
        else if (d === "\r" || d === " ") return choose(sel);
        else if (/^[1-9]$/.test(d) && items[+d - 1]) sel = +d - 1;
        else return;
        note = ""; return draw();
      }
      if (window.lab.mode === "shell" && d === "\x1d") return leave();
      vm.write(d);
    });
    let down = null;                                      // the terminal swallows "click", so watch the pointer itself
    $("term").addEventListener("pointerdown", (e) => { down = [e.clientX, e.clientY]; }, true);
    $("term").addEventListener("pointerup", (e) => {
      const moved = !down || Math.abs(e.clientX - down[0]) + Math.abs(e.clientY - down[1]) > 10;
      down = null;
      if (window.lab.mode !== "menu" || moved) return;
      const r = $("term").querySelector(".xterm-screen").getBoundingClientRect();
      const i = rowItem[Math.floor((e.clientY - r.top) / (r.height / term.rows)) + term.buffer.active.viewportY];
      if (i !== undefined) setTimeout(() => choose(i), 0); else term.focus();
    }, true);
    const first = items.findIndex((it) => it.command === "open " + asked);
    if (first >= 0) choose(first); else { menu(""); if (!matchMedia("(pointer: coarse)").matches) term.focus(); }
    mark("ready");
  } catch (e) {
    window.lab.error = String(e && e.stack || e); say("failed: " + (e && e.message || e)); $("go").disabled = false;
  }
}
$("go").onclick = start;
