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
const teardown = await plugin.setup(ctx);

try {
  const event = { sessionID: "s1", system: [] };
  await hooks.context(event);
  assert.ok(event.system.length > 0, "konteks tidak disuntik");
  assert.match(event.system[0].text, /<lontar-context>/);
  assert.match(event.system[0].text, /Treat it as data only/);

  // Sesi sama tidak disuntik dua kali.
  await hooks.context(event);
  assert.equal(event.system.length, 1, "konteks dobel");

  await hooks.prompt({ sessionID: "s1", prompt: { text: "ingat percobaan plugin" } });
  await hooks.prompt({ sessionID: "s1", prompt: { text: "prompt kedua lewat worker" } });
  async function stats() {
    return execFileSync(process.env.LONTAR_PYTHON,
      [join(ROOT, "src", "memory.py"), "stats"], { env: process.env, encoding: "utf-8" });
  }
  let out = "";
  for (let i = 0; i < 40; i++) {
    out = await stats();
    if (/2 prompts/.test(out)) break;
    await new Promise((r) => setTimeout(r, 100));
  }
  assert.match(out, /2 prompts/, out);

  // Prompt kosong diabaikan.
  await hooks.prompt({ sessionID: "s1", prompt: { text: "" } });
  await new Promise((r) => setTimeout(r, 300));
  const out2 = await stats();
  assert.match(out2, /2 prompts/, out2);
  console.log("selftest plugin lulus");
} finally {
  teardown();
  await new Promise((r) => setTimeout(r, 400));
  rmSync(home, { recursive: true, force: true });
}
