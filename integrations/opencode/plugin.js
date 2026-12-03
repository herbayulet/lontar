// OpenCode plugin for Lontar. Installed by `lontar install --opencode`.
//
// Two jobs, both fail-open:
//  1. Inject a short project context once per session (no daemon, one process).
//  2. Record user prompts through one worker process per session (no model
//     call, no embedding, no process per prompt).
//
// If anything breaks, OpenCode keeps working without memory.

import { execFile, spawn } from "node:child_process";
import { fileURLToPath } from "node:url";
import { dirname, resolve } from "node:path";

const HERE = dirname(fileURLToPath(import.meta.url));
// The installer replaces the string below with the absolute repository path.
const INSTALLED_HOME = "__LONTAR_HOME__";
const HOME = process.env.LONTAR_HOME
  || (INSTALLED_HOME.startsWith("__") ? resolve(HERE, "../..") : INSTALLED_HOME);
const PYTHON = process.env.LONTAR_PYTHON || (process.platform === "win32" ? "python" : "python3");
const ENTRY = resolve(HOME, "src", "memory.py");

function run(args, input = "") {
  return new Promise((ok) => {
    try {
      const child = execFile(
        PYTHON,
        [ENTRY, ...args],
        { timeout: 8000, maxBuffer: 1024 * 1024 },
        (error, stdout) => ok(error ? "" : String(stdout || "")),
      );
      if (input && child.stdin) {
        child.stdin.end(input);
      }
    } catch {
      ok("");
    }
  });
}

// Satu proses Python per sesi untuk menyimpan prompt. Spawn per prompt berarti
// ~110 ms CPU setiap giliran; proses ini menerima baris JSON dan berhenti saat
// menganggur atau saat sesi ditutup.
let worker = null;
let idle = null;

function stopWorker() {
  if (idle) clearTimeout(idle);
  idle = null;
  const w = worker;
  worker = null;
  if (!w) return;
  try { w.stdin.end(); } catch {}
  setTimeout(() => { try { w.kill(); } catch {} }, 200);
}

function sendPrompt(payload) {
  try {
    if (!worker) {
      worker = spawn(PYTHON, [ENTRY, "prompt-serve"],
        { stdio: ["pipe", "ignore", "ignore"], windowsHide: true });
      worker.on("error", () => { worker = null; });
      worker.on("exit", () => { worker = null; });
    }
    worker.stdin.write(JSON.stringify(payload) + "\n");
    if (idle) clearTimeout(idle);
    idle = setTimeout(stopWorker, 120000);
  } catch {
    stopWorker();
  }
}

async function runWithRetry(args, input = "", tries = 2) {
  for (let i = 0; i < tries; i++) {
    const out = await run(args, input);
    if (out.trim()) return out;
  }
  return "";
}

export default {
  id: "lontar",
  async setup(ctx) {
    const delivered = new Set();
    const directory = ctx?.location?.directory || process.cwd();

    if (ctx?.session?.hook) {
      try {
        await ctx.session.hook("context", async (event) => {
          const sessionID = String(event?.sessionID ?? "");
          if (!sessionID || delivered.has(sessionID) || !Array.isArray(event.system)) return;
          delivered.add(sessionID);
          const text = await runWithRetry(["begin", "--project", directory, "--client", "opencode", "--limit", "5"]);
          if (text.trim()) event.system.push({ type: "text", text: text.trim() });
        });
      } catch (error) {
        console.error("[lontar] context hook:", error);
      }

      try {
        await ctx.session.hook("prompt", async (event) => {
          const text = typeof event?.prompt?.text === "string" ? event.prompt.text : "";
          const session = String(event?.sessionID ?? "");
          if (text.trim().length < 2) return;
          // Tidak di-await: giliran user tidak menunggu proses Python selesai.
          sendPrompt({ body: text, project: directory, client: "opencode", session });
        });
      } catch (error) {
        console.error("[lontar] prompt hook:", error);
      }
    }

    return () => { stopWorker(); };
  },
};
