"""Pelatih skill: perbaiki teks skill lewat uji, simpan hanya kalau skornya naik.

Cara kerja, mirip SkillOpt tetapi gerbangnya tugasmu sendiri:
1. Jalankan tugas dengan skill sekarang, catat yang gagal.
2. Kirim kegagalan ke model, minta versi skill yang lebih baik.
3. Uji versi baru di tugas latih dan tugas validasi.
4. Pakai hanya kalau skor validasi naik, atau seri dengan token lebih sedikit.
5. Tulis skill terbaik ke <out>/skill.best.md

usage:
  python3 harness/coach.py --skill skill.md --tasks tasks.json --out runs/2026-12-03
      [--iters 3] [--cmd 'opencode run --format json --archived --auto "$COACH_PROMPT"']
      [--max-calls 40]

tasks.json:
  {"tasks": [{"id": "a", "prompt": "...", "expect": ["kata", "kata lain"]}, ...],
   "validation": [{"id": "v", "prompt": "...", "expect": ["..."]}]}

Prompt dikirim lewat variabel lingkungan COACH_PROMPT supaya tanda kutip aman.
Keluaran perintah dibaca apa adanya. Kalau keluarannya JSON OpenCode, token dijumlahkan.
"""
import argparse, json, os, re, subprocess, sys
from datetime import datetime
from pathlib import Path

DEFAULT_CMD = 'opencode run --format json --archived --auto "$COACH_PROMPT"'


def run_command(cmd, prompt, cwd=".", timeout=600):
    """Jalankan satu perintah agen. Kembalikan teks balasan dan token."""
    env = dict(os.environ, COACH_PROMPT=prompt)
    r = subprocess.run(cmd, shell=True, cwd=cwd, env=env, text=True,
                       capture_output=True, timeout=timeout)
    tokens, texts = 0, []
    for line in (r.stdout or "").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            texts.append(line)
            continue
        if ev.get("type") == "text":
            texts.append(ev.get("part", {}).get("text", ""))
        elif ev.get("type") == "step_finish":
            t = ev.get("part", {}).get("tokens") or {}
            tokens += t.get("input", 0) + t.get("output", 0)
    return "\n".join(texts), tokens


def passes(task, answer):
    if task.get("expect"):
        low = answer.lower()
        return all(x.lower() in low for x in task["expect"])
    if task.get("check"):
        r = subprocess.run(task["check"], shell=True, text=True, capture_output=True,
                           timeout=600, cwd=task.get("cwd", "."))
        return r.returncode == 0
    raise ValueError(f"tugas {task.get('id')} tidak punya expect atau check")


def evaluate(runner, tasks, skill, cwd="."):
    results = []
    for t in tasks:
        prompt = f"{skill}\n\n---\n\nTugas: {t['prompt']}"
        answer, tokens = runner(prompt, cwd)
        results.append({"id": t["id"], "ok": passes(t, answer), "tokens": tokens,
                        "answer": answer[-300:]})
    score = sum(1 for r in results if r["ok"]) / len(results)
    return score, results


def score_of(results):
    return sum(1 for r in results if r["ok"]) / max(1, len(results))


def build_mutation_prompt(skill, failures, max_words=400):
    fails = "\n\n".join(f"Tugas {f['id']}: jawaban tidak memenuhi syarat.\nJawaban: {f['answer']}" for f in failures)
    return (f"Kamu pelatih skill. Perbaiki instruksi berikut agar lulus tugas yang gagal, "
            f"tanpa mengorbankan yang sudah lulus. Balas HANYA markdown skill, maksimal {max_words} kata.\n\n"
            f"## Skill sekarang\n{skill}\n\n## Kegagalan\n{fails}")


def parse_skill(text):
    text = text.strip()
    m = re.match(r"^```(?:markdown|md)?\n(.*?)\n```$", text, re.S)
    return (m.group(1) if m else text).strip()


def card(best, history, tasks, validations, candidates, iters):
    """Kartu hasil latihan, gaya model card: apa yang dilatih, skornya berapa."""
    acc = sum(1 for h in history if h.get("accepted"))
    return f"""# Kartu skill

Dibuat: {datetime.now().isoformat(timespec="seconds")}

| | |
|---|---|
| Tugas latih | {len(tasks)} |
| Tugas validasi | {len(validations)} |
| Iterasi dijalankan | {iters} |
| Kandidat per iterasi | {candidates} |
| Kandidat diterima | {acc} |
| Skor latih akhir | {best['train']:.2f} |
| Skor validasi akhir | {best['val']:.2f} |
| Token terpakai | {best['tokens']} |

Riwayat:

{chr(10).join(f"- iterasi {h['iter']}: latih {h['train']:.2f}, validasi {h['val']:.2f}, {'dipakai' if h.get('accepted') else 'dibuang'}" for h in history)}
"""


def optimise(runner, mutator, train, val, skill, iters=3, candidates=2, log=print):
    base_score, base_res = evaluate(runner, train, skill)
    val_score, val_res = evaluate(runner, val, skill)
    best = {"skill": skill, "train": base_score, "val": val_score,
            "tokens": sum(r["tokens"] for r in base_res)}
    history = [{"iter": 0, "train": base_score, "val": val_score, "accepted": True}]
    log(f"iter 0: latih {base_score:.2f}, validasi {val_score:.2f}")

    for i in range(1, iters + 1):
        failures = [r for r in base_res if not r["ok"]]
        if not failures:
            log("semua tugas latih lulus, berhenti")
            break
        pool = []
        for _ in range(max(1, candidates)):
            candidate = parse_skill(mutator(build_mutation_prompt(skill, failures)))
            if not candidate or len(candidate) < 20:
                continue
            c_train, c_res = evaluate(runner, train, candidate)
            c_val, _ = evaluate(runner, val, candidate)
            pool.append({"skill": candidate, "train": c_train, "val": c_val,
                         "tokens": sum(r["tokens"] for r in c_res), "res": c_res})
        if not pool:
            log(f"iter {i}: tidak ada kandidat sah, dilewati")
            continue
        pick = max(pool, key=lambda x: (x["val"], x["train"], -x["tokens"]))
        candidate, c_train, c_val = pick["skill"], pick["train"], pick["val"]
        c_tokens, c_res = pick["tokens"], pick["res"]
        better = (c_val > best["val"]) or (c_val == best["val"] and c_train > best["train"]) \
            or (c_val == best["val"] and c_train == best["train"] and c_tokens < best["tokens"])
        history.append({"iter": i, "train": c_train, "val": c_val,
                        "tokens": c_tokens, "accepted": better})
        log(f"iter {i}: latih {c_train:.2f}, validasi {c_val:.2f}, "
            f"{'dipakai' if better else 'dibuang'}")
        if better:
            best = {"skill": candidate, "train": c_train, "val": c_val, "tokens": c_tokens}
            skill = candidate
            base_res = c_res
            if c_val == 1.0 and c_train == 1.0:
                break
    return best, history


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skill", required=True)
    ap.add_argument("--tasks", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--iters", type=int, default=3)
    ap.add_argument("--candidates", type=int, default=2, help="kandidat skill per iterasi")
    ap.add_argument("--cmd", default=DEFAULT_CMD)
    ap.add_argument("--cwd", default=".")
    ap.add_argument("--dry-run", action="store_true", help="hanya periksa berkas dan jumlah tugas")
    a = ap.parse_args()

    skill = Path(a.skill).read_text(encoding="utf-8")
    data = json.loads(Path(a.tasks).read_text(encoding="utf-8"))
    train, val = data.get("tasks", []), data.get("validation", [])
    if not train or not val:
        sys.exit("tasks.json butuh 'tasks' dan 'validation', keduanya tidak kosong")
    if a.dry_run:
        print(f"{len(train)} tugas latih, {len(val)} tugas validasi, skill {len(skill)} karakter")
        return

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    def runner(prompt, cwd):
        return run_command(a.cmd, prompt, cwd)

    def mutator(prompt):
        text, _ = run_command(a.cmd, prompt, a.cwd)
        return text

    best, history = optimise(runner, mutator, train, val, skill, a.iters, a.candidates)
    (out / "skill.best.md").write_text(best["skill"], encoding="utf-8")
    (out / "skill.card.md").write_text(card(best, history, train, val, a.candidates, a.iters),
                                       encoding="utf-8")
    (out / "hasil.json").write_text(json.dumps({"best": {k: v for k, v in best.items() if k != "skill"},
                                                "history": history,
                                                "waktu": datetime.now().isoformat(timespec="seconds")},
                                               ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nterbaik: latih {best['train']:.2f}, validasi {best['val']:.2f}")
    print(f"skill: {(out / 'skill.best.md').resolve()}")
    print(f"riwayat: {(out / 'hasil.json').resolve()}")
    print(f"kartu: {(out / 'skill.card.md').resolve()}")


if __name__ == "__main__":
    main()
