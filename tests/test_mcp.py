"""Tes permukaan MCP: negosiasi versi, anotasi tool, error tool.

usage: python3 -I tests/test_mcp.py
"""
import importlib.util
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"


def load(home):
    os.environ["AGENT_HARNESS_HOME"] = str(home)
    os.environ["CLAUDE_PROJECTS"] = str(Path(home) / "none")
    os.environ["OPENCODE_DB"] = str(Path(home) / "none.db")
    spec = importlib.util.spec_from_file_location("memory_mcp", SRC / "memory.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        m = load(Path(d) / "home")

        # Klien versi lama tetap dilayani; versi asing jatuh ke versi server.
        for asked in m.SUPPORTED_PROTOCOLS:
            init = m.rpc({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                          "params": {"protocolVersion": asked,
                                     "clientInfo": {"name": "uji", "version": "1"}}})
            assert init["result"]["protocolVersion"] == asked, init
        init = m.rpc({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                      "params": {"protocolVersion": "2030-01-01"}})
        assert init["result"]["protocolVersion"] == m.MCP_VERSION, init
        assert init["result"]["serverInfo"]["version"] == m.SERVER_VERSION

        tools = m.rpc({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})["result"]["tools"]
        for t in tools:
            a = t.get("annotations") or {}
            assert a.get("readOnlyHint") == (t["name"] in m.READ_ONLY_TOOLS), t["name"]
            assert a.get("openWorldHint") is False, t["name"]
        assert {t["name"] for t in tools} >= m.READ_ONLY_TOOLS

        # Tool yang gagal harus mengembalikan isError, bukan error JSON-RPC,
        # supaya model bisa membaca sebabnya.
        bad = m.rpc({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                     "params": {"name": "tidak_ada", "arguments": {}}})
        assert "result" in bad and bad["result"]["isError"] is True, bad
        assert "tool error" in bad["result"]["content"][0]["text"], bad

        # Setiap panggilan tool menutup koneksinya. Tanpa ini server stdio
        # menumpuk handle dan mengunci memory.db di Windows.
        if Path("/proc/self/fd").exists():
            before = len(os.listdir("/proc/self/fd"))
            for _ in range(30):
                m.rpc({"jsonrpc": "2.0", "id": 9, "method": "tools/call",
                       "params": {"name": "memory_status", "arguments": {}}})
            after = len(os.listdir("/proc/self/fd"))
            assert after <= before + 2, (before, after)

        # Versi server tidak boleh melenceng dari paket npm.
        pkg = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
        assert pkg["version"] == m.SERVER_VERSION, (pkg["version"], m.SERVER_VERSION)
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        first = next(l for l in changelog.splitlines() if l.startswith("## "))
        assert m.SERVER_VERSION in first, (first, m.SERVER_VERSION)
    print("selftest MCP lulus")


if __name__ == "__main__":
    main()
