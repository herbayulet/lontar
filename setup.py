"""Siapkan Ollama sebagai model lokal cadangan, termasuk cuplikan konfigurasi OpenCode.

usage:
  python3 harness/setup.py                 # laporan spek, status Ollama, dan cuplikan konfigurasi
  python3 harness/setup.py --check         # keluar 1 kalau Ollama tidak siap
  python3 harness/setup.py --out FILE      # simpan cuplikan ke berkas

Tidak mengubah konfigurasi global apa pun. Yang ditulis hanya berkas cuplikan
yang kamu tempel sendiri, supaya tidak ada kejutan pada pengaturan yang sudah ada.
"""
import argparse, json, shutil, sys, urllib.error, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import local  # noqa: E402

OLLAMA = "http://127.0.0.1:11434"


def installed_models(timeout=2):
    try:
        with urllib.request.urlopen(f"{OLLAMA}/api/tags", timeout=timeout) as r:
            data = json.loads(r.read())
        return [m.get("name", "") for m in data.get("models", []) if m.get("name")]
    except (urllib.error.URLError, OSError, json.JSONDecodeError):
        return None


def pick(model_names, recommended):
    """Pilih model yang sudah terpasang dan paling dekat dengan saran ukuran."""
    if not model_names:
        return ""
    want = recommended.split(":")[0].lower()
    for m in model_names:
        if m.lower().startswith(want):
            return m
    return sorted(model_names)[0]


def snippet(model):
    data = {"provider": {"ollama": {
        "npm": "@ai-sdk/openai-compatible",
        "name": "Ollama lokal",
        "options": {"baseURL": f"{OLLAMA}/v1"},
        "models": {model: {"name": f"{model} (lokal)"}},
    }}}
    return json.dumps(data, ensure_ascii=False, indent=2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--out", default="")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    ram, vram = local.total_ram_gb(), local.gpu_vram_gb()
    rec = local.recommend(ram, vram)
    models = installed_models()
    have_cli = bool(shutil.which("ollama"))
    model = pick(models or [], rec["contoh"])

    report = {"ram_gb": ram, "vram_gb": vram, "ollama_cli": have_cli,
              "ollama_running": models is not None, "models": models or [],
              "saran": rec, "dipakai": model}

    if a.json:
        print(json.dumps(report, ensure_ascii=False, indent=1))
    else:
        print(f"RAM {ram} GB, VRAM {vram} GB" if vram else f"RAM {ram} GB, tanpa GPU khusus")
        print(f"Ollama terpasang: {'ya' if have_cli else 'tidak'}")
        print(f"Ollama berjalan : {'ya' if models is not None else 'tidak'}")
        if models:
            print("Model terpasang: " + ", ".join(models[:8]))
        print(f"Saran model    : {rec['contoh']}" + (f" atau MoE {rec['contoh_moe']}" if rec["contoh_moe"] else ""))
        if not have_cli:
            print("\nPasang Ollama dulu: https://ollama.com/download (Linux, macOS, Windows)")
        if models is not None and not model:
            print(f"Tarik model yang disarankan: ollama pull {rec['contoh']}")
        if model:
            print(f"\nModel yang dipakai: {model}")
            print("Cuplikan untuk opencode.jsonc (tempel di dalam objek utama):\n")
            print(snippet(model))
            print(f"\nLalu jalankan: opencode --model ollama/{model}")

    if a.out:
        out = Path(a.out)
        out.write_text(snippet(model or rec["contoh"]), encoding="utf-8")
        print(f"\ncuplikan disimpan: {out.resolve()}")

    if a.check:
        if models is None:
            print("\nGAGAL: Ollama tidak menjawab di " + OLLAMA, file=sys.stderr)
            sys.exit(1)
        if not model:
            print("\nGAGAL: belum ada model terpasang. Jalankan: ollama pull " + rec["contoh"], file=sys.stderr)
            sys.exit(1)
        print("\nSIAP: Ollama menjawab dan model tersedia")


if __name__ == "__main__":
    main()
