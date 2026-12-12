#!/usr/bin/env python3
"""Ground truth for round-reduced ARADI differentials (exact engine).

Families
  single : exactly one active column, value 1..15, all 32 columns -> 480
           differences. Exact maximum for R = 1 and R = 2 (complete
           enumeration), bounded maximum for R = 3 (model prediction).
  double : exactly two active columns, all 496 column pairs and all 15x15
           value pairs -> 111600 differences. Certified upper bound for every
           difference, plus a candidate-based lower bound for those whose
           upper bound reaches the single-column optimum.

Writes results/baseline_single.json and results/baseline_double.json.
"""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
EXE = os.path.join(ROOT, "src", "exactdiff.exe")
RESULTS = os.path.join(ROOT, "results")
SHARDS = 16


def col_words(col, val):
    return [((val >> i) & 1) << col for i in range(4)]


def fmt(words):
    return " ".join("%08X" % (w & 0xFFFFFFFF) for w in words)


def job(jid, rounds, mode, din, thresh=1, maxstates=1 << 26):
    return "%s %d %s %s %s %d %d" % (jid, rounds, mode, fmt(din), fmt([0, 0, 0, 0]),
                                     thresh, maxstates)


def run_shard(jobs):
    payload = "".join(j + "\n" for j in jobs)
    p = subprocess.run([EXE], input=payload, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError("exactdiff failed (%d): %s" % (p.returncode, p.stderr[-2000:]))
    out = []
    for line in p.stdout.splitlines():
        line = line.strip()
        if line.startswith("{"):
            out.append(json.loads(line))
    return out


def run_all(jobs, shards=SHARDS):
    if not jobs:
        return []
    size = max(1, (len(jobs) + shards - 1) // shards)
    parts = [jobs[i:i + size] for i in range(0, len(jobs), size)]
    results = []
    with ThreadPoolExecutor(max_workers=len(parts)) as ex:
        for r in ex.map(run_shard, parts):
            results.extend(r)
    return results


def din_of(rec):
    return [int(w, 16) for w in rec["din"]]


def main():
    os.makedirs(RESULTS, exist_ok=True)

    single_jobs, meta = [], {}
    for c in range(32):
        for v in range(1, 16):
            din = col_words(c, v)
            for R, cap in ((1, 1 << 26), (2, 1 << 26), (3, 1 << 22)):
                jid = "s_c%02d_v%02d_r%d" % (c, v, R)
                single_jobs.append(job(jid, R, "max", din, 1, cap))
                meta[jid] = {"family": "single", "col": c, "val": v, "rounds": R}

    single = run_all(single_jobs)
    for r in single:
        r.update(meta[r["id"]])
    single.sort(key=lambda r: (r["rounds"], r["col"], r["val"]))
    with open(os.path.join(RESULTS, "baseline_single.json"), "w", encoding="utf-8") as fh:
        json.dump(single, fh, indent=1)

    best_single = max(r["p_lower"] for r in single if r["rounds"] == 2)

    double_jobs, dmeta = [], {}
    for c1 in range(32):
        for c2 in range(c1 + 1, 32):
            for v1 in range(1, 16):
                for v2 in range(1, 16):
                    din = [a ^ b for a, b in zip(col_words(c1, v1), col_words(c2, v2))]
                    jid = "d_c%02d_c%02d_v%02d_v%02d" % (c1, c2, v1, v2)
                    double_jobs.append(job(jid, 2, "ub", din, 1, 1 << 20))
                    dmeta[jid] = {"col1": c1, "col2": c2, "val1": v1, "val2": v2}

    double = run_all(double_jobs)
    for r in double:
        r.update(dmeta[r["id"]])
    double.sort(key=lambda r: r["p_upper"])
    max_ub = double[-1]["p_upper"]

    # Two-column differences whose certified upper bound reaches the
    # single-column optimum need a lower bound before anything can be claimed.
    contested = [r for r in double if r["p_upper"] >= best_single]
    cand = run_all([job(r["id"] + "_cand", 2, "cand", din_of(r), 1, 1 << 20)
                    for r in contested])
    by_id = {r["id"]: r for r in cand}
    best_double_lower = 0.0
    best_double_rec = None
    for r in contested:
        c = by_id.get(r["id"] + "_cand")
        if c is None:
            continue
        r["p_lower"] = c["p_lower"]
        r["best_dout"] = c["best_dout"]
        if c["p_lower"] > best_double_lower:
            best_double_lower = c["p_lower"]
            best_double_rec = r

    # Every contested difference gets a full enumeration: the DDT row supports
    # are 4..8 (not 16), so a two-column difference has only ~1e6..1e7 states.
    deep = contested
    deep_res = run_all([job(r["id"] + "_max", 2, "max", din_of(r), 1, 1 << 28)
                        for r in deep], shards=8)
    deep_by_id = {r["id"]: r for r in deep_res}
    for r in deep:
        d = deep_by_id.get(r["id"] + "_max")
        if d is not None:
            r["p_lower_max"] = d["p_lower"]
            r["exact_max"] = d["exact"]
            r["best_dout_max"] = d["best_dout"]
            r["states_max"] = d["states"]

    # The two-column optimum is only bracketed, not pinned down: the contested
    # inputs are solved exactly, every other input is bounded above only. So the
    # bracket is [best enumerated exact value, max UB over the inputs not enumerated].
    two_col_enum_max = max((r["p_lower_max"] for r in deep
                            if r.get("exact_max") == 1), default=0.0)
    two_col_opt_ub = max(two_col_enum_max,
                         max((r["p_upper"] for r in double
                              if r["p_upper"] < best_single), default=0.0))

    summary = {
        "single_count": len([r for r in single if r["rounds"] == 2]),
        "double_count": len(double),
        "best_single_r2_exact": best_single,
        "double_max_upper_bound": max_ub,
        "double_contested_count": len(contested),
        "double_best_lower_bound": best_double_lower,
        "double_best_lower_bound_id": best_double_rec["id"] if best_double_rec else None,
        "certified_single_column_optimal_within_two_columns":
            bool(all(r.get("exact_max") == 1 and r["p_lower_max"] < best_single
                     for r in deep)),
        "two_column_best_enumerated_max": two_col_enum_max,
        "two_column_optimum_upper_bound": two_col_opt_ub,
        "two_column_unresolved": [r["id"] for r in deep if r.get("exact_max") != 1],
        "deep_enumerated": [
            {"id": r["id"], "p_lower_cand": r.get("p_lower"),
             "p_lower_max": r.get("p_lower_max"), "exact": r.get("exact_max"),
             "best_dout": r.get("best_dout_max"), "p_upper": r["p_upper"],
             "states": r.get("states_max")}
            for r in deep
        ],
    }
    with open(os.path.join(RESULTS, "baseline_double.json"), "w", encoding="utf-8") as fh:
        json.dump({"summary": summary, "lowest_200": double[:200],
                   "highest_200": double[-200:]}, fh, indent=1)

    print("single-column differences: %d" % summary["single_count"])
    for R in (1, 2, 3):
        rows = sorted((r for r in single if r["rounds"] == R),
                      key=lambda r: -r["p_lower"])
        top = rows[0]
        print("R=%d  best p_lower = %.10g (2^%.4f)  col=%d val=%d exact=%d complete=%d"
              % (R, top["p_lower"], top["log2_lower"], top["col"], top["val"],
                 top["exact"], top["complete"]))
        if R == 2:
            print("     best_dout = %s" % " ".join(top["best_dout"]))
            print("     top-5 single-column R=2:")
            for r in rows[:5]:
                print("       col=%2d val=%2d  p=%.10g (2^%.4f)  dout=%s"
                      % (r["col"], r["val"], r["p_lower"], r["log2_lower"],
                         " ".join(r["best_dout"])))
    print("two-column differences: %d" % len(double))
    print("  max certified upper bound      = %.10g (2^%.4f)"
          % (max_ub, double[-1]["log2_upper"]))
    print("  lowest certified upper bound   = %.10g (2^%.4f) at %s"
          % (double[0]["p_upper"], double[0]["log2_upper"], double[0]["id"]))
    print("  contested (ub >= best single)  = %d" % len(contested))
    print("  best two-column lower bound    = %.10g%s"
          % (best_double_lower, " at " + best_double_rec["id"] if best_double_rec else ""))
    print("  certified: single-column optimal within <=2 columns: %s"
          % summary["certified_single_column_optimal_within_two_columns"])
    print("  best two-column enumerated exact = %.10g"
          % summary["two_column_best_enumerated_max"])
    print("  two-column optimum upper bound   = %.10g"
          % summary["two_column_optimum_upper_bound"])
    print("  unresolved two-column differences: %d"
          % len(summary["two_column_unresolved"]))
    for r in summary["deep_enumerated"][:5]:
        print("    deep %s cand=%.10g exact_max=%s states=%s"
              % (r["id"], r["p_lower_cand"], r.get("p_lower_max"), r.get("states")))


if __name__ == "__main__":
    sys.exit(main())
