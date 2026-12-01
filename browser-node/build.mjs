// Run by build-snapshot.sh inside its sandbox:   node build.mjs build        boot, install, save the machine
//                                              node build.mjs check ADDR   restore it and open the app at ADDR
// Environment: UNKLAB_DIR (holds pkg/, alpine.erofs and the result vm.snap); for "build" also UNKLAB_PRELOAD
// (preload.py), UNKLAB_CLIENT (.tgz with the alternet/ folder), RNS_URL and RNS_SHA256 (the Reticulum wheel).
import { readFileSync, writeFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";
function need(name) { const v = process.env[name]; if (!v) { console.log("missing environment variable", name); process.exit(2); } return v; }
const DIR = resolve(need("UNKLAB_DIR"));
const { createKernel, directBackend, encodeSnapshot, decodeSnapshot } = await import(pathToFileURL(join(DIR, "pkg/dist/node.mjs")).href);
const mode = process.argv[2], MEM = 192, dec = new TextDecoder();
const distro = join(DIR, "alpine.erofs");                   // our verified copy, no download needed
if (mode !== "build" && !(mode === "check" && process.argv[3])) { console.log("usage: build.mjs build | check ADDRESS"); process.exit(2); }
console.log("distro", distro);
let out = "";
function watch(vm) { vm.onOutput((b) => { out += dec.decode(b); }); }
const clean = () => out.replace(/\x1b\[[0-9;?]*[ -\/]*[@-~]|\r/g, "");
async function until(re, s, every = 300) {
  const end = Date.now() + s * 1000;
  while (Date.now() < end) { if (re.test(clean())) return true; await new Promise((r) => setTimeout(r, every)); }
  return false;
}
function die(m) { console.log(m, "\n", clean().slice(-1500)); process.exit(1); }
const t0 = Date.now();
// Copy a host file into the guest through its terminal (the guest cannot read host files), as NAME.b64.
async function send(vm, path, name) {
  const data = readFileSync(path), text = data.toString("base64");
  console.log("sending", name, data.length, "bytes");
  for (let i = 0; i < text.length; i += 800) {              // one terminal line holds at most 4096 characters
    out = ""; vm.write(`echo ${text.slice(i, i + 800)} >> ${name}.b64; echo CH''UNK-${name}-${i}\n`);
    if (!await until(new RegExp(`CHUNK-${name}-${i}\\b`), 30, 30)) die("could not send " + name);
  }
  return createHash("sha256").update(data).digest("hex");
}
if (mode === "build") {
  const preload = need("UNKLAB_PRELOAD"), client = need("UNKLAB_CLIENT"), url = need("RNS_URL"), sum = need("RNS_SHA256");
  if (/['\s]/.test(url) || !/^[0-9a-f]{64}$/.test(sum)) die("bad RNS_URL or RNS_SHA256");
  const vm = await createKernel({ distro, net: directBackend(), memoryMiB: MEM, cpus: 1 }); watch(vm);
  if (!await until(/\u21d2 $/, 90)) die("no prompt");
  const preloadSum = await send(vm, preload, "p");
  const clientSum = await send(vm, client, "c");
  out = "";
  vm.write(`sudo apk add -q python3 py3-cryptography && mkdir -p L && wget -qO r.whl '${url}' && echo '${sum}  r.whl' | sha256sum -c - && python3 -m zipfile -e r.whl L && rm r.whl && base64 -d c.b64 > c.tgz && echo '${clientSum}  c.tgz' | sha256sum -c - && tar xzf c.tgz -C L && rm c.b64 c.tgz && base64 -d p.b64 > p.py && rm p.b64 && echo '${preloadSum}  p.py' | sha256sum -c - && python3 -c "import ast;ast.parse(open('p.py').read())" && sync && df -m / && echo INSTALL''ED\n`);
  if (!await until(/INSTALLED/, 200)) die("install failed");
  console.log("installed", (Date.now() - t0) / 1000, "s"); console.log(clean().match(/Filesystem[\s\S]{0,160}/)?.[0]);
  vm.write("clear; PYTHONPATH=$HOME/L python3 p.py\n");
  if (!await until(/PRELOADED/, 150)) die("preload failed");
  await new Promise((r) => setTimeout(r, 3000));
  await vm.snapshot({ commit: (s) => writeFileSync(join(DIR, "vm.snap"), encodeSnapshot(s)) });
  console.log("saved after", (Date.now() - t0) / 1000, "s");
} else {
  const restore = decodeSnapshot(readFileSync(join(DIR, "vm.snap")));
  const vm = await createKernel({ distro, net: directBackend(), memoryMiB: MEM, cpus: 1, restore }); watch(vm);
  vm.write(`open ${process.argv[3]}\n`);
  const ok = await until(/Shared room[^\n]*/, 120);
  console.log("restore:", ok ? "room shown" : "NOT shown", (Date.now() - t0) / 1000, "s");
  console.log(clean().split("\n").filter((l) => /RAND|Shared room|Error|Traceback/.test(l)).join("\n"));
  if (!ok) console.log(clean().slice(-1200));
}
process.exit(0);
