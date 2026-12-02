"""Arena: adu skill asli, pelatih Lontar, dan (opsional) SkillOpt di tugas yang sama.

usage:
  python3 harness/arena.py --skill skill.md --tasks tasks.json --out runs/arena
      [--repeat 2] [--min-gain 0.05] [--opponent-cmd "perintah-skillopt"]

Kontrak lawan (opsional):
  perintah dijalankan sekali dengan env COACH_TASKS=<path tasks> dan COACH_SKILL=<path skill>,
  dan harus menulis skill hasilnya ke path di env COACH_OUT.
  Tanpa --opponent-cmd, arena hanya membandingkan skill asli dengan pelatih Lontar.

Keluar 0 hanya kalau pelatih menang atas dasar dan (kalau ada lawan) tidak kalah dari lawan.
Itu pemicu untuk mengklaim "lebih baik" di README. Tanpa angka, tidak ada klaim.
"""
import argparse, json, os, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import coach  # noqa: E402


def evaluate_skill(runner, tasks, skill):
    score, results = coach.evaluate(runner, tasks, skill)
    return {"pass": score, "tokens": sum(r["tokens"] for r in results), "results": results}


def mean(xs):
    return sum(xs) / len(xs) if xs else 0.0


def summarise(runs):
    return {"pass": mean([r["pass"] for r in runs]),
            "tokens": mean([r["tokens"] for r in runs]),
            "n": len(runs)}


def verdict(ours, base, opponent=None, min_gain=0.05):
    gain = ours["pass"] - base["pass"]
    reasons = [f"selisih dari dasar {gain:+.2f}"]
    if gain < min_gain and ours["pass"] < 1.0:
        return "kalah", reasons + [f"butuh kenaikan minimal {min_gain:.2f}"]
    if ours["pass"] == base["pass"] == 1.0 and ours["tokens"] >= base["tokens"]:
        return "seri", reasons + ["skor sama, token tidak lebih hemat"]
    if opponent:
        if ours["pass"] < opponent["pass"]:
            return "kalah", reasons + [f"lawan {opponent['pass']:.2f}"]
        if ours["pass"] == opponent["pass"] and ours["tokens"] > opponent["tokens"]:
            return "kalah", reasons + ["skor sama, token lebih boros dari lawan"]
        reasons.append(f"lawan {opponent['pass']:.2f}, token lawan {opponent['tokens']:.0f}")
    return "menang", reasons


def run_opponent(cmd, tasks_path, skill_path, out_path):
    env = dict(os.environ, COACH_TASKS=str(tasks_path), COACH_SKILL=str(skill_path),
               COACH_OUT=str(out_path))
    r = subprocess.run(cmd, shell=True, env=env, text=True, capture_output=True, timeout=7200)
    if r.returncode != 0 or not Path(out_path).exists():
        raise RuntimeError(f"lawan gagal ({r.returncode}): {(r.stderr or r.stdout)[-300:]}")
    return Path(out_path).read_text(encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skill", required=True)
    ap.add_argument("--tasks", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--repeat", type=int, default=2)
    ap.add_argument("--iters", type=int, default=2)
    ap.add_argument("--min-gain", type=float, default=0.05)
    ap.add_argument("--cmd", default=coach.DEFAULT_CMD)
    ap.add_argument("--opponent-cmd", default="")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    skill_text = Path(a.skill).read_text(encoding="utf-8")
    data = json.loads(Path(a.tasks).read_text(encoding="utf-8"))
    train, val = data.get("tasks", []), data.get("validation", [])
    if not train or not val:
        sys.exit("tasks.json butuh 'tasks' dan 'validation'")
    if a.dry_run:
        print(f"{len(train)} latih, {len(val)} validasi, repeat {a.repeat}, "
              f"lawan {'ada' if a.opponent_cmd else 'tidak ada'}")
        return

    def runner(prompt, cwd):
        return coach.run_command(a.cmd, prompt, cwd)

    def mutator(prompt):
        return coach.run_command(a.cmd, prompt, ".")[0]

    base_runs, ours_runs, opp_runs = [], [], []
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for i in range(a.repeat):
        base_runs.append(evaluate_skill(runner, val, skill_text))
        best, _ = coach.optimise(runner, mutator, train, val, skill_text, a.iters, log=lambda *_: None)
        (out / f"skill-{i}.md").write_text(best["skill"], encoding="utf-8")
        ours_runs.append(evaluate_skill(runner, val, best["skill"]))
        if a.opponent_cmd:
            cand = run_opponent(a.opponent_cmd, Path(a.tasks).resolve(), Path(a.skill).resolve(),
                                out / f"lawan-{i}.md")
            opp_runs.append(evaluate_skill(runner, val, cand))
        print(f"putaran {i + 1}/{a.repeat} selesai")

    base, ours = summarise(base_runs), summarise(ours_runs)
    opp = summarise(opp_runs) if opp_runs else None
    result, reasons = verdict(ours, base, opp, a.min_gain)
    report = {"dasar": base, "pelatih": ours, "lawan": opp, "putusan": result,
              "alasan": reasons, "min_gain": a.min_gain, "repeat": a.repeat}
    (out / "arena.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=1))
    sys.exit(0 if result == "menang" else 1)


if __name__ == "__main__":
    main()
