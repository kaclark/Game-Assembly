// One worker owns one Python game session. The UI only receives JSON snapshots.
const CONFIG_URL = new URL("../game-assembly.json", import.meta.url);
let pyodide;
let runtime;
let timer;

async function get(url, binary = false) {
  const response = await fetch(new URL(url, CONFIG_URL));
  if (!response.ok) throw new Error(`Cannot load ${url} (${response.status}).`);
  return binary ? new Uint8Array(await response.arrayBuffer()) : response.text();
}

function execute(command) {
  pyodide.globals.set("request_json", JSON.stringify(command));
  return JSON.parse(pyodide.runPython("runtime.command(request_json)"));
}

function schedule(result) {
  clearTimeout(timer);
  if (!result.next_command) return;
  timer = setTimeout(() => {
    try {
      const next = execute(result.next_command);
      self.postMessage({ type: "state", state: next.state });
      schedule(next);
    } catch (error) {
      self.postMessage({ type: "fatal", error: String(error.message || error) });
    }
  }, result.delay_ms);
}

async function initialize() {
  self.postMessage({ type: "loading", message: "Loading Python runtime…" });
  const config = JSON.parse(await get("game-assembly.json"));
  if (config.format !== 1) throw new Error("Unsupported Game Assembly manifest.");
  const { loadPyodide } = await import(config.pyodide_url);
  pyodide = await loadPyodide();
  self.postMessage({ type: "loading", message: "Loading game engine…" });
  pyodide.FS.mkdirTree("/game");
  await Promise.all(config.sources.map(async (name) => {
    const target = `/game/${name.slice("runtime/".length)}`;
    const parent = target.slice(0, target.lastIndexOf("/"));
    pyodide.FS.mkdirTree(parent);
    pyodide.FS.writeFile(target, await get(name, name.endsWith(".zip")));
  }));
  for (const name of ["__init__.py", "runtime.py"]) {
    pyodide.FS.mkdirTree("/game/game_assembly");
    pyodide.FS.writeFile(`/game/game_assembly/${name}`, await get(`runtime/game_assembly/${name}`));
  }
  const assets = Object.fromEntries(await Promise.all(Object.entries(config.assets).map(
    async ([key, url]) => [key, JSON.parse(await get(url))])));
  pyodide.globals.set("assets_json", JSON.stringify(assets));
  pyodide.globals.set("entry_module", config.entry.module);
  pyodide.globals.set("entry_factory", config.entry.factory);
  pyodide.runPython(`
import importlib, json, sys
sys.path.insert(0, "/game")
for source in ${JSON.stringify(config.sources.filter(name => name.endsWith(".zip")).map(name => `/game/${name.slice("runtime/".length)}`))}:
    sys.path.insert(0, source)
from game_assembly.runtime import Runtime
factory = getattr(importlib.import_module(entry_module), entry_factory)
runtime = Runtime(factory(json.loads(assets_json)))
`);
  const result = execute({ command: "state" });
  self.postMessage({ type: "ready", state: result.state });
  schedule(result);
}

const ready = initialize().catch((error) => {
  self.postMessage({ type: "fatal", error: String(error.message || error) });
  throw error;
});

self.onmessage = async ({ data }) => {
  const { id, command } = data || {};
  try {
    await ready;
    if (!command || typeof command.command !== "string") throw new Error("Command name required.");
    const result = execute(command);
    self.postMessage({ type: "response", id, state: result.state });
    schedule(result);
  } catch (error) {
    self.postMessage({ type: "response", id, error: String(error.message || error) });
  }
};
