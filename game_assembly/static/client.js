"";
/** Request tracking and state events for a Game Assembly worker. */
export class GameClient {
  constructor(workerUrl = new URL("./worker.js", import.meta.url), { workerFactory } = {}) {
    this.worker = workerFactory ? workerFactory(workerUrl) : new Worker(workerUrl, { type: "module" });
    this.pending = new Map();
    this.listeners = new Map();
    this.nextId = 0;
    this.state = null;
    this.closed = false;
    this.ready = new Promise((resolve, reject) => {
      this.resolveReady = resolve;
      this.rejectReady = reject;
    });
    this.worker.onmessage = ({ data }) => this.receive(data);
    this.worker.onerror = ({ message }) => this.fail(new Error(message || "Game worker failed."));
  }

  on(type, listener) {
    if (!this.listeners.has(type)) this.listeners.set(type, new Set());
    this.listeners.get(type).add(listener);
    return () => this.listeners.get(type)?.delete(listener);
  }

  emit(type, value) {
    for (const listener of this.listeners.get(type) || []) listener(value);
  }

  receive(data) {
    if (data.type === "loading") this.emit("loading", data.message);
    if (data.type === "fatal") this.fail(new Error(data.error));
    if (data.type === "ready") {
      this.state = data.state;
      this.resolveReady(data.state);
      this.emit("state", data.state);
    }
    if (data.type === "state") {
      this.state = data.state;
      this.emit("state", data.state);
    }
    if (data.type === "response") {
      const task = this.pending.get(data.id);
      if (!task) return;
      this.pending.delete(data.id);
      if (data.error) task.reject(new Error(data.error));
      else {
        this.state = data.state;
        this.emit("state", data.state);
        task.resolve(data.state);
      }
    }
  }

  fail(error) {
    this.rejectReady(error);
    for (const task of this.pending.values()) task.reject(error);
    this.pending.clear();
    this.emit("error", error);
  }

  command(command) {
    if (this.closed) return Promise.reject(new Error("Game client is closed."));
    if (!command || typeof command.command !== "string") return Promise.reject(new Error("Command name required."));
    return new Promise((resolve, reject) => {
      const id = ++this.nextId;
      this.pending.set(id, { resolve, reject });
      this.worker.postMessage({ id, command });
    });
  }

  close() {
    if (this.closed) return;
    this.closed = true;
    this.fail(new Error("Game client closed."));
    this.worker.terminate();
  }
}
