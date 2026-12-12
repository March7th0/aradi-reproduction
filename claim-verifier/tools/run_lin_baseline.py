#!/usr/bin/env python3
"""Baseline for the exact key-averaged 2-round linear capacity of ARADI.

Mirrors tools/run_baseline.py on the differential side, but for masks:
  phase 1  480 single-column input masks   -> exact maximum over the output mask
  phase 2  111,600 two-column input masks  -> certified upper bound only
  phase 3  every two-column mask whose bound reaches the best single-column
           capacity -> full enumeration

The optimum over "at most two active columns" is certified only when every
two-column mask either was enumerated completely or has a bound strictly below
the best capacity found. That condition is checked here, not assumed.

Output: results/linear_baseline.json
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
EXE = os.path.join(ROOT, "src", "exactlin.exe")
RESULTS = os.path.join(ROOT, "results")


def mask_words(pairs):
    """pairs: list of (column, 4-bit value) -> (w, x, y, z) words."""
    w = x = y = z = 0
    for c, v in pairs:
        w |= (v & 1) << c
        x |= ((v >> 1) & 1) << c
        y |= ((v >> 2) & 1) << c
        z |= ((v >> 3) & 1) << c
    return w, x, y, z


def fmt(words):
    return " ".join("%08x" % v for v in words)


def run_jobs(jobs):
    payload = "\n".join(jobs) + "\n"
    p = subprocess.run([EXE], input=payload, capture_output=True, text=True)
    if p.returncode != 0:
        sys.stderr.write(p.stderr)
        raise SystemExit("exactlin failed with exit %d" % p.returncode)
    out = {}
    for line in p.stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        rec = json.loads(line)
        out[rec["id"]] = rec
    return out


def single_masks():
    for c in range(32):
        for v in range(1, 16):
            yield [(c, v)]


def double_masks():
    for c1 in range(32):
        for c2 in range(c1 + 1, 32):
            for v1 in range(1, 16):
                for v2 in range(1, 16):
                    yield [(c1, v1), (c2, v2)]


def main():
    single = list(single_masks())
    double = list(double_masks())
    print("single-column masks: %d, two-column masks: %d" % (len(single), len(double)))

    jobs = []
    for i, pairs in enumerate(single):
        jobs.append("s%d 2 max %s 00000000 00000000 00000000 00000000 0" % (i, fmt(mask_words(pairs))))
    res_single = run_jobs(jobs)

    best_single = None
    single_records = []
    for i, pairs in enumerate(single):
        rec = dict(res_single["s%d" % i])
        if not rec.get("complete"):
            raise SystemExit("single-column enumeration incomplete for s%d" % i)
        rec["pairs"] = pairs
        single_records.append(rec)
        if best_single is None or rec["lower"] > best_single["lower"]:
            best_single = rec
    best_single_cap = best_single["lower"]
    optimal_single = [r for r in single_records if abs(r["lower"] - best_single_cap) < 1e-15]
    print("best single-column capacity: %.10g = 2^%.4f  (alpha=%s, beta=%s)"
          % (best_single_cap, __import__("math").log2(best_single_cap),
             best_single["pairs"], best_single["best_beta"]))
    print("single-column masks reaching it: %d of %d" % (len(optimal_single), len(single)))

    jobs = []
    for i, pairs in enumerate(double):
        jobs.append("d%d 2 ub %s 00000000 00000000 00000000 00000000 0" % (i, fmt(mask_words(pairs))))
    res_ub = run_jobs(jobs)

    best_single_cap = best_single["lower"]
    contested = [i for i in range(len(double)) if res_ub["d%d" % i]["upper"] >= best_single_cap]
    print("two-column masks whose certified bound reaches the best single-column capacity: %d"
          % len(contested))

    enumerated = {}
    if contested:
        jobs = []
        for i in contested:
            jobs.append("d%d 2 max %s 00000000 00000000 00000000 00000000 0"
                         % (i, fmt(mask_words(double[i]))))
        enumerated = run_jobs(jobs)

    best_two = None
    incomplete = []
    for i in contested:
        rec = enumerated["d%d" % i]
        if not rec.get("complete"):
            incomplete.append(i)
        if best_two is None or rec["lower"] > best_two["lower"]:
            best_two = dict(rec)
            best_two["pairs"] = double[i]

    max_ub_rest = 0.0
    for i in range(len(double)):
        if i in contested:
            continue
        u = res_ub["d%d" % i]["upper"]
        if u > max_ub_rest:
            max_ub_rest = u

    overall = best_single_cap
    if best_two is not None and best_two["lower"] > overall:
        overall = best_two["lower"]

    certified = (not incomplete) and (max_ub_rest < overall)
    unresolved = []
    for i in incomplete:
        rec = enumerated["d%d" % i]
        if rec["upper"] >= overall:
            unresolved.append(i)
    if unresolved:
        certified = False

    out = {
        "rounds": 2,
        "scope": "input mask with at most two active columns",
        "single_column_masks": len(single),
        "two_column_masks": len(double),
        "best_single_column": best_single,
        "optimal_single_column_count": len(optimal_single),
        "optimal_single_column": [{"pairs": r["pairs"], "beta": r["best_beta"]}
                                 for r in optimal_single],
        "best_two_column": best_two,
        "contested_two_column": len(contested),
        "incomplete_enumerations": len(incomplete),
        "unresolved_two_column": [double[i] for i in unresolved],
        "max_upper_bound_over_non_contested_two_column": max_ub_rest,
        "overall_best_capacity": overall,
        "overall_best_log2": __import__("math").log2(overall) if overall > 0 else None,
        "certified_optimal_within_two_columns": certified,
    }
    with open(os.path.join(RESULTS, "linear_baseline.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
        fh.write("\n")
    print("two-column best enumerated: %s" % (("%.10g = 2^%.4f" % (best_two["lower"],
          __import__("math").log2(best_two["lower"]))) if best_two else "none"))
    print("max certified bound over the other two-column masks: %.10g = 2^%.4f"
          % (max_ub_rest, __import__("math").log2(max_ub_rest) if max_ub_rest > 0 else float("-inf")))
    print("overall best capacity: %.10g = 2^%.4f" % (overall, __import__("math").log2(overall)))
    print("certified optimal within two active columns: %s" % certified)
    if incomplete:
        print("incomplete enumerations: %d (of which %d leave the optimum unresolved)"
              % (len(incomplete), len(unresolved)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
