#!/usr/bin/env python3
"""Validate the exact linear capacity against an independent sampling estimate.

src/linsample.c uses the real key schedule and the real encryption and shares no
code with src/exactlin.c beyond aradi_core.h, so agreement here checks the LAT
formula, the transpose of the linear layer and the key-independence argument at
once. Pairs come from results/linear_baseline.json (the certified optimum) plus a
few more masks whose exact maximum is computed on the fly.

Output: results/linear_validation.json
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
RESULTS = os.path.join(ROOT, "results")
EXACT = os.path.join(ROOT, "src", "exactlin.exe")
SAMPLE = os.path.join(ROOT, "src", "linsample.exe")


def words_from_hex(h):
    return [int(h[i:i + 8], 16) for i in range(0, 32, 8)]


def hex_from_words(ws):
    return "".join("%08x" % w for w in ws)


def mask_words(pairs):
    w = x = y = z = 0
    for c, v in pairs:
        w |= (v & 1) << c
        x |= ((v >> 1) & 1) << c
        y |= ((v >> 2) & 1) << c
        z |= ((v >> 3) & 1) << c
    return [w, x, y, z]


def fmt(ws):
    return " ".join("%08x" % w for w in ws)


def run_exact(jobs):
    payload = "\n".join(jobs) + "\n"
    p = subprocess.run([EXACT], input=payload, capture_output=True, text=True)
    if p.returncode != 0:
        sys.stderr.write(p.stderr)
        raise SystemExit("exactlin failed")
    return {json.loads(l)["id"]: json.loads(l) for l in p.stdout.splitlines() if l.strip()}


def run_sample(pairs, rounds, keys, n, seed):
    payload = "\n".join(fmt(a) + " " + fmt(b) for a, b in pairs) + "\n"
    p = subprocess.run([SAMPLE, str(rounds), str(keys), str(n), str(seed)],
                       input=payload, capture_output=True, text=True)
    if p.returncode != 0:
        sys.stderr.write(p.stderr)
        raise SystemExit("linsample failed")
    return [json.loads(l) for l in p.stdout.splitlines() if l.strip()]


def main():
    rounds = 2
    keys = int(os.environ.get("LIN_KEYS", "2000"))
    n = int(os.environ.get("LIN_N", "65536"))
    seed = int(os.environ.get("LIN_SEED", "20261212"))

    with open(os.path.join(RESULTS, "linear_baseline.json"), encoding="utf-8") as fh:
        base = json.load(fh)

    cases = []
    best = base["best_single_column"]
    cases.append(("certified optimum", mask_words(best["pairs"]), words_from_hex(best["best_beta"])))

    extra_masks = [[(7, 3)], [(19, 12)], [(3, 5), (20, 11)], [(31, 15)]]
    jobs = []
    for i, pairs in enumerate(extra_masks):
        jobs.append("x%d %d max %s 00000000 00000000 00000000 00000000 0"
                     % (i, rounds, fmt(mask_words(pairs))))
    res = run_exact(jobs)
    for i, pairs in enumerate(extra_masks):
        rec = res["x%d" % i]
        cases.append(("argmax of %s" % pairs, mask_words(pairs), words_from_hex(rec["best_beta"])))

    # a deliberately unoptimised pair: the certified optimum's alpha with a random beta
    cases.append(("optimum alpha, random beta", mask_words(best["pairs"]),
                  [0x12345678, 0x9abcdef0, 0x0f1e2d3c, 0x4b5a6978]))

    jobs = []
    for i, (_, a, b) in enumerate(cases):
        jobs.append("c%d %d cap %s %s 0" % (i, rounds, fmt(a), fmt(b)))
    exact = run_exact(jobs)

    samples = run_sample([(a, b) for _, a, b in cases], rounds, keys, n, seed)

    out = []
    print("%-28s %14s %14s %12s %s" % ("case", "exact", "sampled", "stderr", "within 99%"))
    for i, (name, a, b) in enumerate(cases):
        ex = exact["c%d" % i]["capacity"]
        sm = samples[i]
        diff = sm["estimate"] - ex
        ok = abs(diff) <= 2.58 * sm["stderr"] + 1e-15
        print("%-28s %14.10g %14.10g %12.3g %s" % (name, ex, sm["estimate"], sm["stderr"],
                                                 "yes" if ok else "NO"))
        out.append({
            "case": name,
            "alpha": hex_from_words(a),
            "beta": hex_from_words(b),
            "exact_capacity": ex,
            "sampled_estimate": sm["estimate"],
            "stderr": sm["stderr"],
            "keys": sm["keys"],
            "plaintexts_per_key": sm["n"],
            "difference": diff,
            "within_99_percent": ok,
        })

    with open(os.path.join(RESULTS, "linear_validation.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"rounds": rounds, "cases": out}, fh, indent=1, ensure_ascii=False)
        fh.write("\n")
    bad = [c for c in out if not c["within_99_percent"]]
    print("%d of %d cases inside the 99%% interval" % (len(out) - len(bad), len(out)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
