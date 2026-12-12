#!/usr/bin/env python3
"""Empirical validation of the exact engine with independent sampling.

The exact engine computes key-averaged differential probabilities in closed
form (R <= 2) or under the independent-round-key model (R = 3). This script
samples the same events with src/diffcount.c -- a completely separate code
path, a fresh 256-bit master key per pair -- and checks whether the exact or
modelled probability lies inside the 99% Wilson interval of the sample.

It also measures the optimal R = 2 differential with one fixed key, to show
how far a single key can sit from the key-averaged value.

Writes results/validation.json.
"""
import json
import math
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
EXE = os.path.join(ROOT, "src", "diffcount.exe")
RESULTS = os.path.join(ROOT, "results")
SHARDS = 16
Z99 = 2.5758293035489004
SEED = 20261212


def fmt(words):
    return " ".join("%08X" % (int(w, 16) & 0xFFFFFFFF) for w in words)


def job(jid, rounds, din, dout, n_confirm, key_mode="random", seed=SEED):
    return "%s %d exact %s %s 0 %d 1 %d %s" % (
        jid, rounds, fmt(din), fmt(dout), n_confirm, seed, key_mode)


def run_shard(jobs):
    payload = "".join(j + "\n" for j in jobs)
    p = subprocess.run([EXE], input=payload, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError("diffcount failed (%d): %s" % (p.returncode, p.stderr[-2000:]))
    return [json.loads(l) for l in p.stdout.splitlines() if l.strip().startswith("{")]


def run_all(jobs, shards=SHARDS):
    size = max(1, (len(jobs) + shards - 1) // shards)
    parts = [jobs[i:i + size] for i in range(0, len(jobs), size)]
    out = []
    with ThreadPoolExecutor(max_workers=len(parts)) as ex:
        for r in ex.map(run_shard, parts):
            out.extend(r)
    return out


def wilson(c, n):
    if n == 0:
        return (0.0, 1.0)
    p = c / n
    d = 1.0 + Z99 * Z99 / n
    centre = (p + Z99 * Z99 / (2.0 * n)) / d
    half = Z99 * math.sqrt(p * (1.0 - p) / n + Z99 * Z99 / (4.0 * n * n)) / d
    return (max(0.0, centre - half), min(1.0, centre + half))


def main():
    with open(os.path.join(RESULTS, "baseline_single.json"), encoding="utf-8") as fh:
        single = json.load(fh)

    cases = []

    r1 = sorted((r for r in single if r["rounds"] == 1), key=lambda r: -r["p_lower"])
    for r in r1[:2]:
        cases.append({"id": "val_r1_%s" % r["id"], "rounds": 1, "din": r["din"],
                      "dout": r["best_dout"], "p": r["p_lower"], "source": "exact",
                      "n": 1 << 20, "key_mode": "random"})

    r2 = sorted((r for r in single if r["rounds"] == 2), key=lambda r: -r["p_lower"])
    for r in r2[:8]:
        cases.append({"id": "val_r2_%s" % r["id"], "rounds": 2, "din": r["din"],
                      "dout": r["best_dout"], "p": r["p_lower"], "source": "exact",
                      "n": 1 << 24, "key_mode": "random"})

    weak = [r for r in r2 if r["p_lower"] > 0 and -14.0 <= r["log2_lower"] <= -10.0]
    weak.sort(key=lambda r: -r["p_lower"])
    for r in weak[::max(1, len(weak) // 4)][:4]:
        cases.append({"id": "val_r2weak_%s" % r["id"], "rounds": 2, "din": r["din"],
                      "dout": r["best_dout"], "p": r["p_lower"], "source": "exact",
                      "n": 1 << 28, "key_mode": "random"})

    r3 = sorted((r for r in single if r["rounds"] == 3), key=lambda r: -r["p_lower"])
    for r in r3[:3]:
        cases.append({"id": "val_r3_%s" % r["id"], "rounds": 3, "din": r["din"],
                      "dout": r["best_dout"], "p": r["p_lower"], "source": "model",
                      "n": 1 << 32, "key_mode": "random"})

    top = r2[0]
    cases.append({"id": "val_r2_fixedkey", "rounds": 2, "din": top["din"],
                  "dout": top["best_dout"], "p": top["p_lower"], "source": "exact",
                  "n": 1 << 24, "key_mode": "fixed"})

    jobs = [job(c["id"], c["rounds"], c["din"], c["dout"], c["n"], c["key_mode"])
            for c in cases]
    res = {r["id"]: r for r in run_all(jobs)}

    out = []
    for c in cases:
        r = res.get(c["id"])
        if r is None:
            continue
        hits = r["candidates"][0]["count_confirm"] if r["candidates"] else 0
        n = r["n_confirm"]
        lo, hi = wilson(hits, n)
        p_emp = hits / n
        rec = dict(c)
        rec.update({"hits": hits, "n_used": n, "p_emp": p_emp, "ci_lo": lo, "ci_hi": hi,
                    "contains": bool(lo <= c["p"] <= hi),
                    "log2_ratio": (math.log2(p_emp / c["p"]) if p_emp > 0 and c["p"] > 0
                                   else None),
                    "seconds": r.get("seconds")})
        out.append(rec)

    with open(os.path.join(RESULTS, "validation.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)

    print("%-34s %-6s %-12s %-12s %-12s %-9s %s"
          % ("case", "R", "p_ref", "p_emp", "ci_lo", "ci_hi", "in_ci"))
    for r in out:
        print("%-34s %-6d %-12.6g %-12.6g %-12.6g %-9.6g %s"
              % (r["id"][:34], r["rounds"], r["p"], r["p_emp"], r["ci_lo"], r["ci_hi"],
                 "yes" if r["contains"] else "NO"))
    exact_cases = [r for r in out if r["source"] == "exact" and r["key_mode"] == "random"]
    model_cases = [r for r in out if r["source"] == "model"]
    print("exact cases inside 99%% CI: %d/%d"
          % (sum(1 for r in exact_cases if r["contains"]), len(exact_cases)))
    print("model cases inside 99%% CI: %d/%d"
          % (sum(1 for r in model_cases if r["contains"]), len(model_cases)))
    for r in out:
        if r["key_mode"] == "fixed":
            print("fixed key: p_emp=%.8g vs key-averaged %.8g (log2 ratio %.4f)"
                  % (r["p_emp"], r["p"], r["log2_ratio"] if r["log2_ratio"] is not None
                     else float("nan")))


if __name__ == "__main__":
    sys.exit(main())
