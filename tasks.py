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

HOME = Path(os.environ.get("AGENT_HARNESS_HOME", Path.home() / ".agent-harness"))
STATUS = ("todo", "done", "forced")


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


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
    tail = (out[-1] if out else "") or (err[-1] if err else "")
    return r.returncode == 0, tail[:200]


def find(data, tid):
    for t in data["tasks"]:
        if t["id"] == tid:
            return t
    return None


def cmd_add(a):
    path, proj = store(a.project)
    data = load(path)
    if not a.check and not a.manual:
        sys.exit("tugas butuh --check <perintah> atau --manual")
    tid = next_id(data)
    data["tasks"].append({"id": tid, "title": a.title, "check": a.check or "",
                          "manual": bool(a.manual), "status": "todo",
                          "evidence": "", "note": "", "created_at": now(), "updated_at": now()})
    save(path, data)
    print(f"tugas #{tid} ditambah di {path}")


def cmd_list(a):
    path, _ = store(a.project)
    data = load(path)
    if not data["tasks"]:
        print("belum ada tugas")
        return
    for t in data["tasks"]:
        print(f"#{t['id']:<3} {t['status']:<6} {t['title']}"
              + (f"  [{t['evidence']}]" if t["evidence"] else ""))


def cmd_check(a):
    path, proj = store(a.project)
    data = load(path)
    picked = [t for t in data["tasks"] if a.id is None or t["id"] == a.id]
    if not picked:
        sys.exit("tugas tidak ada")
    failed = 0
    for t in picked:
        if t["manual"]:
            print(f"#{t['id']} {t['title']}: manual, tidak bisa diperiksa mesin")
            continue
        ok, ev = run_check(t["check"], proj)
        t["evidence"] = ev
        t["updated_at"] = now()
        if ok and t["status"] == "todo":
            t["status"] = "done"
            print(f"#{t['id']} lulus, ditandai selesai: {t['title']}")
        elif ok:
            print(f"#{t['id']} lulus: {t['title']}")
        else:
            t["status"] = "todo"
            failed += 1
            print(f"#{t['id']} GAGAL: {t['title']}  ({ev})")
    save(path, data)
    if failed:
        sys.exit(1)


def cmd_done(a):
    path, proj = store(a.project)
    data = load(path)
    t = find(data, a.id)
    if not t:
        sys.exit("tugas tidak ada")
    if a.force:
        t.update(status="forced", note=a.note or "selesai paksa", updated_at=now())
    elif t["manual"]:
        t.update(status="done", note=a.note or "manual", updated_at=now())
    else:
        ok, ev = run_check(t["check"], proj)
        t["evidence"] = ev or ("lulus" if ok else "gagal tanpa keluaran")
        t["updated_at"] = now()
        if not ok:
            save(path, data)
            sys.exit(f"#{t['id']} belum lulus, status tidak diubah: {t['evidence']}")
        t["status"] = "done"
    save(path, data)
    print(f"#{t['id']} {t['status']}: {t['title']}")


def cmd_reopen(a):
    path, _ = store(a.project)
    data = load(path)
    t = find(data, a.id)
    if not t:
        sys.exit("tugas tidak ada")
    t.update(status="todo", evidence="", updated_at=now())
    save(path, data)
    print(f"#{t['id']} dibuka lagi")


def cmd_report(a):
    path, proj = store(a.project)
    data = load(path)
    rows = data["tasks"]
    if not rows:
        print("belum ada tugas")
        return
    print(f"proyek: {proj}")
    print(f"{'id':>3}  {'status':<7} {'judul':<40} bukti")
    for t in rows:
        title = t["title"][:38]
        ev = (t["evidence"] or t["note"] or "-")[:40]
        print(f"{t['id']:>3}  {t['status']:<7} {title:<40} {ev}")
    done = sum(1 for t in rows if t["status"] == "done")
    forced = sum(1 for t in rows if t["status"] == "forced")
    print(f"\n{done} selesai bersih, {forced} selesai paksa, {len(rows) - done - forced} belum")
    if done != len(rows):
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
