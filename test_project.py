"""Tes indeks proyek dan alat MCP-nya. usage: python3 -I harness/test_project.py"""
import json, os, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJ = str(HERE / "project.py")
MEM = str(HERE / "memory.py")


def cli(args, env, ok=True, cwd=None):
    r = subprocess.run([sys.executable, "-I", PROJ] + args, text=True, capture_output=True,
                       env=env, cwd=cwd)
    if ok is not None and (r.returncode == 0) != ok:
        raise AssertionError(f"{args} keluar {r.returncode}\n{r.stdout}\n{r.stderr}")
    return r


def mcp(env, calls):
    lines = [json.dumps({"jsonrpc": "2.0", "id": i + 1, "method": m, "params": p})
             for i, (m, p) in enumerate(calls)]
    r = subprocess.run([sys.executable, "-I", MEM, "serve"], input="\n".join(lines) + "\n",
                       text=True, capture_output=True, env=env, timeout=120)
    return [json.loads(x) for x in r.stdout.splitlines() if x.strip()]


def main():
    with tempfile.TemporaryDirectory() as d:
        home = Path(d) / "home"
        proj = Path(d) / "demo"
        (proj / "pkg").mkdir(parents=True)
        (proj / "graphify-out").mkdir()
        (proj / "app.py").write_text("def slugify(text):\n    return text.lower()\n", encoding="utf-8")
        (proj / "pkg" / "util.js").write_text("export function makeId() { return 1 }\n", encoding="utf-8")
        (proj / "README.md").write_text("# Demo project\n\nThis is a demo.\n", encoding="utf-8")
        (proj / "package.json").write_text(json.dumps({"scripts": {"test": "node t.js"}}), encoding="utf-8")
        (proj / "graphify-out" / "junk.md").write_text("# junk\n", encoding="utf-8")
        env = dict(os.environ, AGENT_HARNESS_HOME=str(home))

        r = cli(["index", "--project", str(proj)], env)
        assert "3 berkas" in r.stdout or "4 berkas" in r.stdout, r.stdout
        assert "junk" not in cli(["search", "junk", "--project", str(proj)], env).stdout

        r = cli(["search", "slugify", "--project", str(proj)], env)
        assert "app.py" in r.stdout, r.stdout

        r = cli(["brief", "--project", str(proj)], env)
        out = r.stdout
        assert "demo" in out and "Titik masuk" in out and "npm" not in out, out
        assert "test -> node t.js" in out, out
        assert "Demo project" in out, out

        # MCP: sebelum allow ditolak, sesudah allow menjawab
        res = mcp(env, [("tools/call", {"name": "project_brief", "arguments": {"project": str(proj)}})])
        assert "belum diizinkan" in res[0]["result"]["content"][0]["text"], res
        cli(["allow", "--project", str(proj)], env)
        res = mcp(env, [("tools/call", {"name": "project_brief", "arguments": {"project": str(proj)}}),
                        ("tools/call", {"name": "project_search",
                                        "arguments": {"project": str(proj), "query": "slugify"}})])
        assert "Berkas terindeks" in res[0]["result"]["content"][0]["text"], res[0]
        assert "app.py" in res[1]["result"]["content"][0]["text"], res[1]

    print("selftest proyek lulus")


if __name__ == "__main__":
    main()
