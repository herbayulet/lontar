"""Gerbang promosi: optimizer ML mengusulkan skill, Lontar yang memutuskan.

Alurnya sengaja sederhana:
  1. jalankan skill lama pada tugas latih + validasi,
  2. kirim skill + kegagalan ke perintah optimizer (stdin JSON),
  3. jalankan kandidat pada tugas yang sama,
  4. promosikan hanya jika validasi naik minimal --min-gain.

Optimizer boleh GEPA, DSPy, atau skrip apa pun. Lontar tidak mengimpor library
ML dan tidak mengubah bobot model.

usage:
  python3 src/optimize.py --skill skill.md --tasks bench.json \
    --cmd 'python3 agent.py' --optimizer-cmd 'python3 gepa_wrap.py' \
    --out runs/opt [--min-gain 0.05]
"""
import argparse, json, subprocess, sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import coach


def call_optimizer(cmd, payload, timeout=600, cwd="."):
    r = subprocess.run(cmd, shell=True, input=json.dumps(payload, ensure_ascii=False),
                       text=True, capture_output=True, timeout=timeout, cwd=cwd)
    if r.returncode != 0:
        raise SystemExit(f"optimizer gagal ({r.returncode}): {(r.stderr or r.stdout)[-400:]}")
    out = (r.stdout or "").strip()
    if not out:
        raise SystemExit("optimizer tidak mengembalikan skill")
    try:
        data = json.loads(out)
        if isinstance(data, dict) and isinstance(data.get("skill"), str):
            return data["skill"]
    except json.JSONDecodeError:
        pass
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skill", required=True)
    ap.add_argument("--tasks", required=True)
    ap.add_argument("--cmd", required=True, help="perintah agen yang diuji")
    ap.add_argument("--optimizer-cmd", required=True, help="perintah ML yang mengusulkan skill")
    ap.add_argument("--out", required=True)
    ap.add_argument("--cwd", default=".")
    ap.add_argument("--min-gain", type=float, default=0.05)
    a = ap.parse_args()

    skill = Path(a.skill).read_text(encoding="utf-8")
    data = json.loads(Path(a.tasks).read_text(encoding="utf-8"))
    train, val = data.get("tasks", []), data.get("validation", [])
    if not train or not val:
        sys.exit("tasks.json butuh 'tasks' dan 'validation', keduanya tidak kosong")

    def runner(prompt, cwd):
        return coach.run_command(a.cmd, prompt, cwd)

    base_train, base_res = coach.evaluate(runner, train, skill, a.cwd)
    base_val, _ = coach.evaluate(runner, val, skill, a.cwd)
    failures = [r for r in base_res if not r["ok"]]

    candidate = call_optimizer(a.optimizer_cmd, {
        "skill": skill,
        "failures": [{"id": f["id"], "answer": f["answer"]} for f in failures],
        "train_ids": [t["id"] for t in train],
        "validation_ids": [t["id"] for t in val],
    }, cwd=a.cwd)

    cand_train, _ = coach.evaluate(runner, train, candidate, a.cwd)
    cand_val, _ = coach.evaluate(runner, val, candidate, a.cwd)
    gain = cand_val - base_val
    promoted = gain >= a.min_gain

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "skill.candidate.md").write_text(candidate, encoding="utf-8")
    if promoted:
        (out / "skill.best.md").write_text(candidate, encoding="utf-8")
    report = {
        "baseline": {"train": base_train, "validation": base_val},
        "candidate": {"train": cand_train, "validation": cand_val},
        "gain": round(gain, 4), "min_gain": a.min_gain, "promoted": promoted,
        "failures": len(failures),
        "optimizer": a.optimizer_cmd,
        "waktu": datetime.now().isoformat(timespec="seconds"),
    }
    (out / "result.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"baseline: latih {base_train:.2f}, validasi {base_val:.2f}")
    print(f"kandidat: latih {cand_train:.2f}, validasi {cand_val:.2f} (gain {gain:+.2f})")
    print(f"{'dipromosikan' if promoted else 'ditolak'}: {out / 'result.json'}")
    sys.exit(0 if promoted else 1)


if __name__ == "__main__":
    main()
