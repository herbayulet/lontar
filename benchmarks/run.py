"""Jalankan satu benchmark yang bisa diulang dan dibandingkan.

Yang diukur sederhana: berapa tugas yang lulus, berapa token, berapa detik.
Tidak ada penilaian model. Pemeriksa tugas yang menentukan lulus.

usage:
  python3 benchmarks/run.py --tasks benchmarks/example/tasks.json \
    --cmd 'python3 agent.py' --label baseline --out runs/bench

Hasil: <out>/<label>.json dan ringkasan di layar. Jalankan label lain dengan
perintah yang sama, lalu bandingkan angkanya. Jangan ubah test set setelah
melihat hasil.
"""
import argparse, json, statistics, subprocess, sys, time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import coach


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", required=True)
    ap.add_argument("--cmd", required=True, help="perintah agen yang diuji")
    ap.add_argument("--label", required=True, help="nama run, mis. baseline atau kandidat")
    ap.add_argument("--out", default="runs/bench")
    ap.add_argument("--skill", default="", help="berkas skill yang ditempel ke prompt (opsional)")
    ap.add_argument("--split", default="", choices=["", "test", "validation", "tasks"])
    ap.add_argument("--repeats", type=int, default=1)
    ap.add_argument("--cwd", default=".")
    a = ap.parse_args()

    data = json.loads(Path(a.tasks).read_text(encoding="utf-8"))
    split = a.split or ("test" if data.get("test") else "validation")
    tasks = data.get(split) or []
    if not tasks:
        sys.exit(f"tidak ada tugas di split '{split}'")
    if split != "test":
        print(f"peringatan: memakai split '{split}'. Test set yang tidak pernah dilihat lebih kuat.",
              file=sys.stderr)

    skill = Path(a.skill).read_text(encoding="utf-8") if a.skill else ""

    def runner(prompt, cwd):
        return coach.run_command(a.cmd, prompt, cwd)

    runs = []
    for i in range(max(1, a.repeats)):
        started = time.perf_counter()
        try:
            score, results = coach.evaluate(runner, tasks, skill, a.cwd)
        except Exception as e:
            sys.exit(f"run {i + 1} gagal: {e}")
        runs.append({
            "repeat": i + 1,
            "score": round(score, 4),
            "passed": sum(1 for r in results if r["ok"]),
            "total": len(results),
            "tokens": sum(r["tokens"] for r in results),
            "seconds": round(time.perf_counter() - started, 2),
            "failures": [r["id"] for r in results if not r["ok"]],
        })
        print(f"run {i + 1}: {runs[-1]['passed']}/{runs[-1]['total']} lulus, "
              f"{runs[-1]['tokens']} token, {runs[-1]['seconds']}s")

    summary = {
        "score": round(statistics.mean(r["score"] for r in runs), 4),
        "tokens": round(statistics.mean(r["tokens"] for r in runs), 1),
        "seconds": round(statistics.mean(r["seconds"] for r in runs), 2),
    }
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    result = {
        "label": a.label,
        "cmd": a.cmd,
        "skill": a.skill,
        "tasks": str(Path(a.tasks).resolve()),
        "split": split,
        "repeats": len(runs),
        "datetime": datetime.now().isoformat(timespec="seconds"),
        "summary": summary,
        "runs": runs,
    }
    path = out / f"{a.label}.json"
    path.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n{summary['score']:.2f} skor, {summary['tokens']:.0f} token, "
          f"{summary['seconds']:.1f}s rata-rata")
    print(f"hasil: {path.resolve()}")


if __name__ == "__main__":
    main()
