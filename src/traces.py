"""Jejak hasil tugas: label jujur untuk evaluasi dan pelatihan skill.

Setiap `tasks.py check` menulis satu baris: tugas, agent, model, skill, perintah,
lulus/gagal, bukti. Tidak ada penilaian model; hanya hasil mesin.

usage:
  python3 src/traces.py list [--project .] [--limit 20] [--only fail|pass]
  python3 src/traces.py stats [--project .]
  python3 src/traces.py export --out dataset.jsonl [--only fail|pass]
"""
import argparse, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import memory


def rows(project="", limit=20, only=""):
    con = memory.connect()
    q = "select * from traces"
    where, args = [], []
    if project:
        where.append("project = ?")
        args.append(str(Path(project).resolve()))
    if only == "pass":
        where.append("ok = 1")
    elif only == "fail":
        where.append("ok = 0")
    if where:
        q += " where " + " and ".join(where)
    q += " order by id desc limit ?"
    args.append(limit)
    try:
        return [dict(r) for r in con.execute(q, args)]
    finally:
        con.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?", default="list")
    ap.add_argument("--project", default="")
    ap.add_argument("--limit", type=int, default=20)
    ap.add_argument("--only", default="", choices=["", "pass", "fail"])
    ap.add_argument("--out", default="traces.jsonl")
    ap.add_argument("--model", action="store_true", help="latih jaringan saraf kecil dari jejak ini")
    a = ap.parse_args()

    if a.cmd == "list":
        data = rows(a.project, a.limit, a.only)
        if not data:
            print("no traces yet. Run tasks.py check first.")
            return
        for r in data:
            mark = "pass" if r["ok"] else "FAIL"
            who = " ".join(x for x in (r["agent"], r["model"], r["skill"]) if x) or "-"
            print(f"#{r['id']:<4} {mark:<4} {r['created_at'][:19]} {who:<24} {r['title'][:50]}")
        return

    if a.cmd == "stats":
        data = rows(a.project, 100000, "")
        if not data:
            print("no traces yet")
            return
        passed = sum(1 for r in data if r["ok"])
        print(f"{len(data)} traces, {passed} pass, {len(data) - passed} fail")
        by = {}
        for r in data:
            key = r["skill"] or r["agent"] or "unattributed"
            by.setdefault(key, [0, 0])
            by[key][0 if r["ok"] else 1] += 1
        for key, (p, f) in sorted(by.items(), key=lambda x: -(x[1][0] + x[1][1]))[:15]:
            print(f"{key[:40]:<40} {p:>4} pass {f:>4} fail")
        if a.model:
            import learn
            learn.report(a.project)
        return

    if a.cmd == "export":
        data = rows(a.project, 1000000, a.only)[::-1]
        out = Path(a.out)
        with out.open("w", encoding="utf-8") as f:
            for r in data:
                f.write(json.dumps({
                    "project": r["project"], "task_id": r["task_id"], "title": r["title"],
                    "agent": r["agent"], "model": r["model"], "skill": r["skill"],
                    "check": r["check_cmd"], "ok": bool(r["ok"]),
                    "evidence": r["evidence"], "created_at": r["created_at"],
                }, ensure_ascii=False) + "\n")
        print(f"{len(data)} traces exported to {out.resolve()}")
        return

    sys.exit(__doc__)


if __name__ == "__main__":
    main()
