import { createKernel, directBackend, fetchDistro, encodeSnapshot, decodeSnapshot } from "file:///var/lib/unklab/pkg/dist/node.mjs";
import { readFileSync, writeFileSync } from "node:fs";
const mode = process.argv[2], MEM = 192, dec = new TextDecoder();
const distro = "/var/lib/unklab/alpine.erofs";             // our verified copy (b7f5c84d...), no download needed
console.log("distro", distro);
let out = "";
function watch(vm) { vm.onOutput((b) => { out += dec.decode(b); }); }
const clean = () => out.replace(/\x1b\[[0-9;?]*[ -\/]*[@-~]|\r/g, "");
async function until(re, s) {
  const end = Date.now() + s * 1000;
  while (Date.now() < end) { if (re.test(clean())) return true; await new Promise((r) => setTimeout(r, 300)); }
  return false;
}
function die(m) { console.log(m, "\n", clean().slice(-1500)); process.exit(1); }
const t0 = Date.now();
if (mode === "build") {
  const vm = await createKernel({ distro, net: directBackend(), memoryMiB: MEM, cpus: 1 }); watch(vm);
  if (!await until(/\u21d2 $/, 90)) die("no prompt");
  const py = readFileSync("/var/lib/unklab/preload.py").toString("base64");
  for (let i = 0; i < py.length; i += 800) {                // one terminal line holds at most 4096 characters
    out = ""; vm.write(`echo ${py.slice(i, i + 800)} >> p.b64; echo CH''UNK${i}\n`);
    if (!await until(new RegExp(`CHUNK${i}\\b`), 30)) die("could not send the script");
  }
  vm.write(`sudo apk add -q python3 py3-cryptography && mkdir -p L && wget -qO r.whl ${process.argv[3]} && python3 -m zipfile -e r.whl L && rm r.whl && wget -qO- https://y-0-x.com/core.tgz | tar xz -C L && base64 -d p.b64 > p.py && rm p.b64 && python3 -c "import ast;ast.parse(open('p.py').read())" && sync && df -m / && echo INSTALL''ED\n`);
  if (!await until(/INSTALLED/, 200)) die("install failed");
  console.log("installed", (Date.now() - t0) / 1000, "s"); console.log(clean().match(/Filesystem[\s\S]{0,160}/)?.[0]);
  vm.write("clear; PYTHONPATH=$HOME/L python3 p.py\n");
  if (!await until(/PRELOADED/, 150)) die("preload failed");
  await new Promise((r) => setTimeout(r, 3000));
  await vm.snapshot({ commit: (s) => writeFileSync("/var/lib/unklab/vm.snap", encodeSnapshot(s)) });
  console.log("saved after", (Date.now() - t0) / 1000, "s");
} else {
  const restore = decodeSnapshot(readFileSync("/var/lib/unklab/vm.snap"));
  const vm = await createKernel({ distro, net: directBackend(), memoryMiB: MEM, cpus: 1, restore }); watch(vm);
  vm.write("open 2902e49884dceb56a84322d7374fcc64\n");
  const ok = await until(/Shared room[^\n]*/, 120);
  console.log("restore:", ok ? "room shown" : "NOT shown", (Date.now() - t0) / 1000, "s");
  console.log(clean().split("\n").filter((l) => /RAND|Shared room|Error|Traceback/.test(l)).join("\n"));
  if (!ok) console.log(clean().slice(-1200));
}
process.exit(0);
