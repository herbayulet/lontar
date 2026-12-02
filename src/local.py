"""Deteksi kemampuan mesin dan sarankan ukuran model lokal yang masuk akal.

usage:
  python3 harness/local.py            # laporan spek dan saran
  python3 harness/local.py --json     # untuk skrip lain

Bukan pengunduh model. Dia hanya menghitung anggaran memori dan memberi contoh
perintah Ollama yang sesuai. Jalan di Linux, macOS, dan Windows.
"""
import argparse, json, os, platform, shutil, subprocess, sys


def total_ram_gb():
    try:
        if sys.platform.startswith("linux"):
            return round(os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") / 1e9, 1)
        if sys.platform == "darwin":
            out = subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True).stdout
            return round(int(out.strip()) / 1e9, 1)
        if sys.platform == "win32":
            import ctypes

            class M(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            m = M(); m.dwLength = ctypes.sizeof(M)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return round(m.ullTotalPhys / 1e9, 1)
    except Exception:
        pass
    return 0.0


def gpu_vram_gb():
    if not shutil.which("nvidia-smi"):
        return 0.0
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=10).stdout
        vals = [int(x) for x in out.split() if x.strip().isdigit()]
        return round(max(vals) / 1024, 1) if vals else 0.0
    except Exception:
        return 0.0


def recommend(ram, vram):
    """Anggaran bobot: VRAM kalau ada, kalau tidak 50 persen RAM. Sisanya untuk sistem."""
    budget = vram * 0.9 if vram else ram * 0.5
    if budget >= 40:
        return {"kelas": "80B ke atas, Q4, butuh server", "contoh": "llama3.3:70b", "contoh_moe": ""}
    if budget >= 20:
        return {"kelas": "30B sampai 32B, Q4", "contoh": "qwen3:32b", "contoh_moe": "qwen3:30b-a3b"}
    if budget >= 12:
        return {"kelas": "14B dense, Q4", "contoh": "qwen3:14b", "contoh_moe": "gpt-oss:20b"}
    if budget >= 8:
        return {"kelas": "8B sampai 9B, Q4", "contoh": "llama3.1:8b", "contoh_moe": ""}
    if budget >= 4:
        return {"kelas": "3B sampai 4B, Q4", "contoh": "llama3.2:3b", "contoh_moe": ""}
    return {"kelas": "1B sampai 2B, Q4", "contoh": "llama3.2:1b", "contoh_moe": ""}


def estimate(ram, vram):
    """Perkiraan kecepatan kasar di CPU vs GPU, untuk model dense Q4."""
    if vram:
        return "GPU: sekitar 15 sampai 40 token per detik untuk model 8B Q4, tergantung kartu"
    if ram >= 32:
        return "CPU: sekitar 2 sampai 4 token per detik untuk 13B Q4"
    if ram >= 16:
        return "CPU: sekitar 3 sampai 6 token per detik untuk 4B Q4, 1 sampai 2 untuk 8B Q4"
    return "CPU: lambat, pakai 1B sampai 3B saja"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    ram, vram = total_ram_gb(), gpu_vram_gb()
    rec = recommend(ram, vram)
    data = {"os": platform.system(), "cpu": platform.processor() or platform.machine(),
            "ram_gb": ram, "vram_gb": vram, "anggaran_bobot_gb": round(vram * 0.9 if vram else ram * 0.5, 1),
            "saran": rec, "kecepatan": estimate(ram, vram)}
    if a.json:
        print(json.dumps(data, ensure_ascii=False, indent=1))
        return
    print(f"Sistem        : {data['os']} ({data['cpu']})")
    print(f"RAM           : {ram} GB")
    print(f"VRAM          : {vram} GB" if vram else "VRAM          : tidak ada GPU khusus")
    print(f"Anggaran bobot: {data['anggaran_bobot_gb']} GB")
    print(f"Kelas model   : {rec['kelas']}")
    print(f"Contoh dense  : ollama run {rec['contoh']}")
    if rec["contoh_moe"]:
        print(f"Contoh MoE    : ollama run {rec['contoh_moe']} (aktif jauh lebih sedikit dari total)")
    print(f"Perkiraan     : {data['kecepatan']}")
    print("\nCatatan: MoE punya banyak parameter total tapi hanya sebagian aktif per token.")
    print("Bobot tetap harus dimuat, jadi kebutuhan memori ikut total, bukan aktif.")


if __name__ == "__main__":
    main()
