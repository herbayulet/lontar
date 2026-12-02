#!/usr/bin/env node
// Thin launcher: keep the product in Python, use npm only for install and PATH.
import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(HERE, "..");
const ENTRY = resolve(ROOT, "src", "lontar.py");

const candidates = [
  process.env.LONTAR_PYTHON,
  process.platform === "win32" ? "py" : null,
  "python3",
  "python",
].filter(Boolean);

if (!existsSync(ENTRY)) {
  console.error(`lontar: entry point missing at ${ENTRY}`);
  process.exit(1);
}

let lastError = null;
for (const python of candidates) {
  const args = python === "py" ? ["-3", ENTRY, ...process.argv.slice(2)]
                               : [ENTRY, ...process.argv.slice(2)];
  const result = spawnSync(python, args, { stdio: "inherit", cwd: process.cwd() });
  if (result.error && result.error.code === "ENOENT") {
    lastError = result.error;
    continue;
  }
  process.exit(result.status ?? 1);
}

console.error("lontar: Python 3.10+ not found. Install Python, or set LONTAR_PYTHON.");
if (lastError) console.error(String(lastError.message));
process.exit(127);
