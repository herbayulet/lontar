"""Daftar tugas yang hanya boleh selesai kalau pemeriksanya lulus.

Ini obat untuk pola "tugas 5 selesai, tugas lain tidak": status tidak ditentukan
oleh agen, tapi oleh perintah pemeriksa yang dijalankan mesin.

usage:
  python3 harness/tasks.py add "Judul tugas" --check "python3 -m pytest -q" --project .
  python3 harness/tasks.py add "Rapat klien" --manual --project .
  python3 harness/tasks.py list [--project .]
  python3 harness/tasks.py check [id] [--project .]
  python3 harness/tasks.py done id [--force] [--note "..."]
  python3 harness/tasks.py reopen id
  python3 harness/tasks.py report [--project .]

Status hanya berubah lewat perintah ini. "done" ditolak kalau pemeriksa gagal.
"--force" tetap dicatat sebagai selesai paksa, bukan selesai bersih.
"""
import argparse, hashlib, json, os, re, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from memory import redact  # noqa: E402

HOME = Path(os.environ.get("AGENT_HARNESS_HOME", Path.home() / ".agent-harness"))
STATUS = ("todo", "done", "forced")
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build",
             ".next", ".tokensave", ".cache", "target", "vendor", ".idea", ".vscode",
             ".opencode", ".claude", ".serena", "coverage", "graphify-out"}


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def fingerprint(project):
    """Sidik jari ringan dari isi folder: path, ukuran, mtime.

    Cukup untuk mendeteksi input yang berubah setelah check lulus. Bukan hash
    konten, jadi perubahan yang mempertahankan mtime dan ukuran tidak tertangkap.
    """
    root = Path(project).resolve()
    h = hashlib.sha256()
    try:
        for p in sorted(root.rglob("*")):
            if any(part in SKIP_DIRS for part in p.parts):
                continue
            if not p.is_file():
                continue
            try:
                st = p.stat()
            except OSError:
                continue
            h.update(f"{p.relative_to(root)}\0{st.st_size}\0{st.st_mtime_ns}\n".encode("utf-8"))
    except OSError:
        return ""
    return h.hexdigest()[:16]


def slug_for(path):
    p = Path(path).resolve()
    clean = re.sub(r"[^a-z0-9]+", "-", p.name.lower()).strip("-")[:32] or "project"
    return f"{clean}-{hashlib.sha256(str(p).encode()).hexdigest()[:6]}"


def store(project):
    d = HOME / "projects" / slug_for(project)
    d.mkdir(parents=True, exist_ok=True)
    return d / "tasks.json", Path(project).resolve()


def load(path):
    if not path.exists():
        return {"tasks": []}
    return json.loads(path.read_text(encoding="utf-8"))


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def next_id(data):
    return max((t["id"] for t in data["tasks"]), default=0) + 1


def run_check(cmd, cwd, timeout=600):
    try:
        r = subprocess.run(cmd, shell=True, cwd=str(cwd), text=True, capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return False, f"timeout {timeout} detik"
    out = (r.stdout or "").strip().splitlines()
    err = (r.stderr or "").strip().splitlines()
    tail = (out[-1] if out else "") or (err[-1] if err else "") or f"exit {r.returncode}"
    return r.returncode == 0, tail[:200]


def find(data, tid):
    for t in data["tasks"]:
        if t["id"] == tid:
            return t
    return None


def is_stale(t, current):
    return bool(t.get("input_hash") and current and t["input_hash"] != current
                and t["status"] in ("done", "forced"))


def trace(proj, t, ok, ev):
    """Simpan label hasil ke memory.db. Gagal mencatat tidak boleh menggagalkan tugas."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import memory
        con = memory.connect()
        memory.record_trace(con, project=str(proj), task_id=t["id"], title=t["title"],
                            check_cmd=t.get("check", ""), ok=ok, evidence=ev,
                            agent=t.get("agent", ""), model=t.get("model", ""),
                            skill=t.get("skill", ""))
        con.close()
    except Exception:
        pass


def cmd_add(a):
    path, proj = store(a.project)
    data = load(path)
    if not a.check and not a.manual:
        sys.exit("a task needs --check <command> or --manual")
    tid = next_id(data)
    data["tasks"].append({"id": tid, "title": a.title, "check": a.check or "",
                          "manual": bool(a.manual), "status": "todo",
                          "evidence": "", "note": "", "created_at": now(), "updated_at": now(),
                          "agent": a.agent, "model": a.model, "skill": a.skill})
    save(path, data)
    print(f"task #{tid} added at {path}")


def cmd_list(a):
    path, _ = store(a.project)
    data = load(path)
    if not data["tasks"]:
        print("no tasks yet")
        return
    fp = fingerprint(a.project)
    for t in data["tasks"]:
        stale = " [stale]" if is_stale(t, fp) else ""
        print(f"#{t['id']:<3} {t['status']:<6} {t['title']}{stale}"
              + (f"  [{t['evidence']}]" if t["evidence"] else ""))


def cmd_check(a):
    path, proj = store(a.project)
    data = load(path)
    picked = [t for t in data["tasks"] if a.id is None or t["id"] == a.id]
    if not picked:
        sys.exit("task not found")
    failed = 0
    fp = fingerprint(proj)
    for t in picked:
        if t["manual"]:
            print(f"#{t['id']} {t['title']}: manual, cannot be machine-checked")
            continue
        ok, ev = run_check(t["check"], proj)
        ev = redact(ev)
        t["evidence"] = ev
        t["updated_at"] = now()
        t["input_hash"] = fp
        t["checked_at"] = now()
        trace(proj, t, ok, ev)
        if ok and t["status"] == "todo":
            t["status"] = "done"
            print(f"#{t['id']} passed, marked done: {t['title']}")
        elif ok:
            print(f"#{t['id']} passed: {t['title']}")
        else:
            t["status"] = "todo"
            failed += 1
            print(f"#{t['id']} FAILED: {t['title']}  ({ev})")
    save(path, data)
    if failed:
        sys.exit(1)


def cmd_done(a):
    path, proj = store(a.project)
    data = load(path)
    fp = fingerprint(proj)
    t = find(data, a.id)
    if not t:
        sys.exit("task not found")
    if a.force:
        t.update(status="forced", note=a.note or "selesai paksa", updated_at=now(),
                 input_hash=fp, checked_at=now())
    elif t["manual"]:
        t.update(status="done", note=a.note or "manual", updated_at=now())
    else:
        ok, ev = run_check(t["check"], proj)
        t["evidence"] = ev or ("lulus" if ok else "gagal tanpa keluaran")
        t["updated_at"] = now()
        trace(proj, t, ok, t["evidence"])
        if not ok:
            save(path, data)
            sys.exit(f"#{t['id']} has not passed, status unchanged: {t['evidence']}")
        t["status"] = "done"
        t["input_hash"] = fp
        t["checked_at"] = now()
    save(path, data)
    print(f"#{t['id']} {t['status']}: {t['title']}")


def cmd_reopen(a):
    path, _ = store(a.project)
    data = load(path)
    t = find(data, a.id)
    if not t:
        sys.exit("task not found")
    t.update(status="todo", evidence="", updated_at=now(), input_hash="", checked_at="")
    save(path, data)
    print(f"#{t['id']} reopened")


def cmd_report(a):
    path, proj = store(a.project)
    data = load(path)
    rows = data["tasks"]
    if not rows:
        print("no tasks yet")
        return
    print(f"project: {proj}")
    print(f"{'id':>3}  {'status':<7} {'title':<40} evidence")
    fp = fingerprint(proj)
    stale = [t for t in rows if is_stale(t, fp)]
    for t in rows:
        title = t["title"][:38]
        ev = (t["evidence"] or t["note"] or "-")[:40]
        label = "stale" if is_stale(t, fp) else t["status"]
        print(f"{t['id']:>3}  {label:<7} {title:<40} {ev}")
    done = sum(1 for t in rows if t["status"] == "done")
    forced = sum(1 for t in rows if t["status"] == "forced")
    print(f"\n{done} clean, {forced} forced, {len(rows) - done - forced} open, {len(stale)} stale")
    print("a pass means the command exited 0 for the current files, not that the work is good")
    if done != len(rows) or stale:
        sys.exit(1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("arg", nargs="?")
    ap.add_argument("id", nargs="?", type=int)
    ap.add_argument("--title", default="")
    ap.add_argument("--check", default="")
    ap.add_argument("--manual", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--note", default="")
    ap.add_argument("--agent", default="")
    ap.add_argument("--model", default="")
    ap.add_argument("--skill", default="")
    ap.add_argument("--project", default=".")
    a = ap.parse_args()
    if a.cmd == "add" and a.arg and not a.title:
        a.title = a.arg
    if a.cmd == "done" and a.arg and a.id is None:
        a.id = int(a.arg)
    if a.cmd == "reopen" and a.arg and a.id is None:
        a.id = int(a.arg)
    if a.cmd == "check" and a.arg and a.id is None:
        a.id = int(a.arg)

    {"add": cmd_add, "list": cmd_list, "check": cmd_check, "done": cmd_done,
     "reopen": cmd_reopen, "report": cmd_report}.get(a.cmd, lambda _: sys.exit(__doc__))(a)


if __name__ == "__main__":
    main()
