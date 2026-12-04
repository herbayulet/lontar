"""Jaringan saraf kecil yang dilatih dari jejak Lontar sendiri.

Dua lapis bobot, SGD, tanpa GPU, tanpa dependensi, tanpa unduhan model. Input:
tabel `traces` (agent, model, skill, judul, perintah check, lulus/gagal). Output:
peluang sebuah kombinasi lulus check berikutnya.

Ini bukan pengganti check. Check tetap satu-satunya sumber kebenaran. Model ini
hanya menebak lebih awal, supaya `coach.py` tidak perlu mencoba semua kandidat.

Kalau data belum cukup, modul menolak melatih dan Lontar tetap memakai perilaku
lamanya. Bobot disimpan di `$AGENT_HARNESS_HOME/learn.json` — data turunan, boleh
dihapus kapan saja dan dilatih ulang.

usage:
  python3 src/learn.py train   [--project .] [--min-rows 40] [--epochs N]
  python3 src/learn.py eval    [--project .]
  python3 src/learn.py predict --agent X --model Y --skill Z [--title "..."]
  python3 src/learn.py info
"""
import argparse, json, math, operator, random, re, sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import memory
import traces

TEXT_BUCKETS = 24
CAPS = {"agent": 8, "model": 8, "skill": 12}
FIELDS = ("agent", "model", "skill")
HIDDEN = 16
SEED = 7
MIN_ROWS = 40
MODEL = memory.HOME / "learn.json"
TOKEN = re.compile(r"[a-z0-9_]+")


def _buckets(text):
    """Bag-of-words yang stabil antar proses; `hash()` Python diacak per proses."""
    import hashlib
    out = []
    for tok in TOKEN.findall((text or "").lower()):
        h = hashlib.blake2b(tok.encode("utf-8"), digest_size=4).digest()
        out.append(int.from_bytes(h, "big") % TEXT_BUCKETS)
    return out


def _vocab(rows):
    """Nilai paling sering per kolom, dipotong ke CAPS. Sisanya jadi vektor nol."""
    vocab = {}
    for field in FIELDS:
        count = {}
        for r in rows:
            v = (r.get(field) or "").strip().lower()
            count[v] = count.get(v, 0) + 1
        ordered = sorted(count, key=lambda k: (-count[k], k))
        vocab[field] = ordered[:CAPS[field]]
    return vocab


def _dims(vocab):
    return TEXT_BUCKETS + sum(len(vocab[f]) for f in FIELDS) + 1


def _vector(row, vocab):
    x = [0.0] * _dims(vocab)
    for i in _buckets(f"{row.get('title', '')} {row.get('check_cmd', '')}"):
        x[i] = 1.0
    off = TEXT_BUCKETS
    for field in FIELDS:
        vals = vocab[field]
        v = (row.get(field) or "").strip().lower()
        if v in vals:
            x[off + vals.index(v)] = 1.0
        off += len(vals)
    x[off] = 1.0 if (row.get("check_cmd") or "").strip() else 0.0
    return x


def _sigmoid(z):
    if z < -60:
        return 0.0
    return 1.0 / (1.0 + math.exp(-z))


def _forward(model, x):
    w1, b1, w2, b2 = model["w1"], model["b1"], model["w2"], model["b2"]
    z1 = [sum(map(operator.mul, w1[j], x)) + b1[j] for j in range(len(w1))]
    h = [v if v > 0 else 0.0 for v in z1]
    return z1, h, _sigmoid(sum(map(operator.mul, w2, h)) + b2)


def fit(rows, epochs=None, hidden=HIDDEN, seed=SEED, lr=0.02, l2=1e-4, eps=1e-8):
    """Latih satu model. `rows` adalah dict dengan kolom tabel traces.

    RMSprop, bukan SGD polos: dengan fitur jarang, langkah tetap per bobot
    membuat bobot yang jarang muncul melompat terlalu jauh dan merusak kalibrasi.
    """
    if not rows:
        raise ValueError("tidak ada trace untuk dilatih")
    vocab = _vocab(rows)
    d = _dims(vocab)
    rng = random.Random(seed)
    scale = 1.0 / math.sqrt(d)
    model = {
        "w1": [[rng.uniform(-scale, scale) for _ in range(d)] for _ in range(hidden)],
        "b1": [0.0] * hidden,
        "w2": [rng.uniform(-scale, scale) for _ in range(hidden)],
        "b2": 0.0,
        "vocab": vocab,
        "hidden": hidden,
        "dims": d,
    }
    data = [(_vector(r, vocab), 1.0 if r.get("ok") else 0.0) for r in rows]
    n = len(data)
    if epochs is None:
        epochs = max(20, min(120, 20000 // max(1, n)))
    avg_w1 = [[0.0] * d for _ in range(hidden)]
    avg_b1 = [0.0] * hidden
    avg_w2 = [0.0] * hidden
    avg_b2 = 0.0
    order = list(range(n))

    def step(g, acc):
        acc = 0.9 * acc + 0.1 * g * g
        return lr * g / (math.sqrt(acc) + eps), acc

    for _ in range(epochs):
        rng.shuffle(order)
        for i in order:
            x, y = data[i]
            z1, h, p = _forward(model, x)
            dz2 = p - y
            w1, w2 = model["w1"], model["w2"]
            for j in range(hidden):
                if z1[j] > 0:
                    dh = w2[j] * dz2
                    row_j = w1[j]
                    for k, xk in enumerate(x):
                        if xk:
                            delta, avg_w1[j][k] = step(dh * xk + l2 * row_j[k], avg_w1[j][k])
                            row_j[k] -= delta
                    delta, avg_b1[j] = step(dh + l2 * model["b1"][j], avg_b1[j])
                    model["b1"][j] -= delta
                delta, avg_w2[j] = step(dz2 * h[j] + l2 * w2[j], avg_w2[j])
                w2[j] -= delta
            delta, avg_b2 = step(dz2, avg_b2)
            model["b2"] -= delta
    model["rows"] = n
    model["trained_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return model


def predict_proba(model, row):
    return _forward(model, _vector(row, model["vocab"]))[2]


def _split(rows, ratio=0.8):
    """Latih di masa lalu, uji di masa depan. Bukan acak: data ini berurutan waktu."""
    n = len(rows)
    cut = max(1, min(n - 1, int(n * ratio)))
    return rows[:cut], rows[cut:]


def evaluate(rows, ratio=0.8, **kw):
    train, test = _split(rows, ratio)
    model = fit(train, **kw)
    hits = 0
    brier = 0.0
    for r in test:
        p = predict_proba(model, r)
        y = 1.0 if r.get("ok") else 0.0
        hits += 1 if (p >= 0.5) == (y == 1.0) else 0
        brier += (p - y) ** 2
    pos = sum(1 for r in train if r.get("ok"))
    base = max(pos, len(train) - pos) / len(train) if train else 0.0
    return {"n_train": len(train), "n_test": len(test),
            "acc": hits / len(test) if test else 0.0,
            "baseline": base, "brier": brier / len(test) if test else 0.0,
            "model": model}


def load(path=MODEL):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def save(model, path=MODEL):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(model), encoding="utf-8")
    return Path(path)


def report(project=""):
    """Dipakai `traces.py stats --model`. Latih, cetak, simpan. Tidak mengklaim apa pun."""
    rows = traces.rows(project, 1000000, "")
    if len(rows) < MIN_ROWS:
        print(f"butuh minimal {MIN_ROWS} trace, ada {len(rows)}. Model tidak dilatih.")
        return None
    res = evaluate(rows)
    gain = res["acc"] - res["baseline"]
    print(f"model: {res['n_train']} latih / {res['n_test']} uji, "
          f"akurasi {res['acc']:.2f} vs tebakan terbanyak {res['baseline']:.2f} "
          f"({gain:+.2f}), brier {res['brier']:.3f}")
    if gain <= 0:
        print("model tidak lebih baik dari tebakan terbanyak; jangan dipakai untuk memilih.")
        return res
    save(fit(rows))
    print(f"bobot disimpan di {MODEL}")
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?", default="info", choices=["train", "eval", "predict", "info"])
    ap.add_argument("--project", default="")
    ap.add_argument("--min-rows", type=int, default=MIN_ROWS)
    ap.add_argument("--epochs", type=int, default=0)
    ap.add_argument("--agent", default="")
    ap.add_argument("--model", default="")
    ap.add_argument("--skill", default="")
    ap.add_argument("--title", default="")
    ap.add_argument("--out", default=str(MODEL))
    a = ap.parse_args()

    if a.cmd == "info":
        m = load(a.out)
        if not m:
            print(f"belum ada model di {a.out}")
            return
        print(f"{m.get('rows')} trace, {m.get('dims')} masukan, "
              f"{m.get('hidden')} unit tersembunyi, dilatih {m.get('trained_at')}")
        return

    if a.cmd == "predict":
        m = load(a.out)
        if not m:
            print(f"belum ada model di {a.out}; jalankan `learn.py train` dulu")
            sys.exit(1)
        p = predict_proba(m, {"agent": a.agent, "model": a.model,
                              "skill": a.skill, "title": a.title})
        print(f"{p:.3f}")
        return

    rows = traces.rows(a.project, 1000000, "")
    if len(rows) < a.min_rows:
        print(f"butuh minimal {a.min_rows} trace, ada {len(rows)}")
        sys.exit(1)

    if a.cmd == "train":
        m = fit(rows, epochs=a.epochs or None)
        print(f"{m['rows']} trace, {m['dims']} masukan, {m['hidden']} unit tersembunyi")
        print(f"bobot disimpan di {save(m, a.out)}")
        return

    if a.cmd == "eval":
        res = evaluate(rows, epochs=a.epochs or None)
        gain = res["acc"] - res["baseline"]
        print(f"{res['n_train']} latih / {res['n_test']} uji")
        print(f"akurasi {res['acc']:.2f} vs tebakan terbanyak {res['baseline']:.2f} ({gain:+.2f})")
        print(f"brier {res['brier']:.3f}")
        return

    sys.exit(__doc__)


if __name__ == "__main__":
    main()
