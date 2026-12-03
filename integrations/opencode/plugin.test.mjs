// Tes plugin OpenCode tanpa client asli: ctx tiruan, hook dipanggil manual.
// usage: node integrations/opencode/plugin.test.mjs
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(HERE, "../..");

const home = mkdtempSync(join(tmpdir(), "lontar-plugin-"));
process.env.AGENT_HARNESS_HOME = home;
process.env.CLAUDE_PROJECTS = join(home, "none");
process.env.OPENCODE_DB = join(home, "none.db");
process.env.LONTAR_PYTHON = process.env.LONTAR_PYTHON
  || (process.platform === "win32" ? "python" : "python3");

const hooks = {};
const ctx = {
  location: { directory: ROOT },
  session: { hook: async (name, fn) => { hooks[name] = fn; } },
};

const plugin = (await import(pathToFileURL(join(HERE, "plugin.js")).href)).default;
assert.equal(plugin.id, "lontar");
await plugin.setup(ctx);

try {
  const event = { sessionID: "s1", system: [] };
  await hooks.context(event);
  assert.ok(event.system.length > 0, "konteks tidak disuntik");
  assert.match(event.system[0].text, /<lontar>/);

  // Sesi sama tidak disuntik dua kali.
  await hooks.context(event);
  assert.equal(event.system.length, 1, "konteks dobel");

  await hooks.prompt({ sessionID: "s1", prompt: { text: "ingat percobaan plugin" } });
  const stats = execFileSync(process.env.LONTAR_PYTHON,
    [join(ROOT, "src", "memory.py"), "stats"], { env: process.env, encoding: "utf-8" });
  assert.match(stats, /1 prompts/, stats);

  // Prompt kosong diabaikan.
  await hooks.prompt({ sessionID: "s1", prompt: { text: "" } });
  const stats2 = execFileSync(process.env.LONTAR_PYTHON,
    [join(ROOT, "src", "memory.py"), "stats"], { env: process.env, encoding: "utf-8" });
  assert.match(stats2, /1 prompts/, stats2);
  console.log("selftest plugin lulus");
} finally {
  rmSync(home, { recursive: true, force: true });
}
