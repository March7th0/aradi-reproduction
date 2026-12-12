#!/usr/bin/env python3
"""Aggregate the claim-verifier experiment into results/summary.md.

Inputs : results/verdicts.json, results/baseline_single.json,
         results/baseline_double.json, results/validation.json,
         results/claims/<arm>_<n>.json
Output : results/summary.md
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
RESULTS = os.path.join(ROOT, "results")


def load(name):
    with open(os.path.join(RESULTS, name), encoding="utf-8") as fh:
        return json.load(fh)


def main():
    v = load("verdicts.json")
    verdicts, invalid = v["verdicts"], v["invalid"]
    single = load("baseline_single.json")
    dbl = load("baseline_double.json")["summary"]
    val = load("validation.json")

    arms = sorted({x["arm"] for x in verdicts})
    samples = sorted({(x["arm"], x["sample"]) for x in verdicts})

    lines = []
    a = lines.append
    a("# ARADI claim-verifier: results")
    a("")
    a("## Ground truth")
    a("")
    a("| quantity | value |")
    a("| --- | --- |")
    a("| best R=2 differential probability, <=2 active columns | %.10g = 2^%.4f |"
      % (dbl["best_single_r2_exact"], math.log2(dbl["best_single_r2_exact"])))
    a("| two-column optimum, lower bound (best of the %d fully enumerated inputs) "
      "| %.10g = 2^%.4f |"
      % (dbl["double_contested_count"], dbl["two_column_best_enumerated_max"],
         math.log2(dbl["two_column_best_enumerated_max"])
         if dbl["two_column_best_enumerated_max"] > 0 else float("-inf")))
    a("| two-column optimum, upper bound (largest certified UB over the inputs "
      "not enumerated) | %.10g = 2^%.4f |"
      % (dbl["two_column_optimum_upper_bound"],
         math.log2(dbl["two_column_optimum_upper_bound"])
         if dbl["two_column_optimum_upper_bound"] > 0 else float("-inf")))
    a("| two-column differences fully enumerated | %d contested, %d unresolved |"
      % (dbl["double_contested_count"], len(dbl["two_column_unresolved"])))
    a("| single-column optimum certified within <=2 columns | %s |"
      % dbl["certified_single_column_optimal_within_two_columns"])
    a("")

    r2 = [r for r in single if r["rounds"] == 2]
    opt = [r for r in r2 if abs(r["p_lower"] - dbl["best_single_r2_exact"]) < 1e-15]
    a("Optimal single-column input differences: %d of %d (column, value) pairs."
      % (len(opt), len(r2)))
    a("")
    a("## Empirical validation of the exact engine")
    a("")
    exact_cases = [r for r in val if r["source"] == "exact" and r["key_mode"] == "random"]
    model_cases = [r for r in val if r["source"] == "model"]
    a("| family | cases | inside 99% Wilson interval |")
    a("| --- | --- | --- |")
    a("| exact engine, R=1 and R=2 | %d | %d |"
      % (len(exact_cases), sum(1 for r in exact_cases if r["contains"])))
    a("| R=3 independent-round-key model | %d | %d |"
      % (len(model_cases), sum(1 for r in model_cases if r["contains"])))
    a("")

    a("## Claims per arm")
    a("")
    a("| arm | samples | claims | SUPPORTED | REFUTED | INCONCLUSIVE | exact ties | score | "
      "best supported k | mean margin | claims on an optimal din |")
    a("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for arm in arms:
        rows = [x for x in verdicts if x["arm"] == arm]
        cnt = {}
        for x in rows:
            cnt[x["verdict"]] = cnt.get(x["verdict"], 0) + 1
        margins = [x["margin"] for x in rows if x["margin"] is not None]
        on_opt = sum(1 for x in rows
                     if x["type"] == "maxprob" and x.get("gap_to_optimum_bits") is not None
                     and abs(x["gap_to_optimum_bits"]) < 1e-9)
        best_k = min((x["k"] for x in rows if x["verdict"] == "SUPPORTED"), default=None)
        a("| %s | %d | %d | %d | %d | %d | %d | %.6g | %s | %s | %d |"
          % (arm, len({x["sample"] for x in rows}), len(rows),
             cnt.get("SUPPORTED", 0), cnt.get("REFUTED", 0),
             cnt.get("INCONCLUSIVE", 0), sum(1 for x in rows if x.get("boundary")),
             sum(x["score"] for x in rows), best_k,
             ("%.2f" % (sum(margins) / len(margins))) if margins else "n/a", on_opt))
    a("")
    a("Margin = claimed k minus the tightest k that would have been true. Negative means "
      "the claim was stronger than the truth and therefore refuted; zero means exactly "
      "tight; positive means supported but weaker than necessary.")
    a("")

    stats = {}
    for arm in arms:
        rows = [x for x in verdicts if x["arm"] == arm]
        stats[arm] = {
            "score": sum(x["score"] for x in rows),
            "refuted": sum(1 for x in rows if x["verdict"] == "REFUTED"),
            "tight": sum(1 for x in rows
                         if x["verdict"] == "SUPPORTED" and x["margin"] == 0),
            "hits": sum(1 for x in rows if x["type"] == "maxprob"
                        and x.get("gap_to_optimum_bits") is not None
                        and abs(x["gap_to_optimum_bits"]) < 1e-9),
        }

    def dominates(p, q):
        better = (stats[p]["score"] >= stats[q]["score"]
                  and stats[p]["refuted"] <= stats[q]["refuted"]
                  and stats[p]["tight"] >= stats[q]["tight"]
                  and stats[p]["hits"] >= stats[q]["hits"])
        strict = (stats[p]["score"] > stats[q]["score"]
                  or stats[p]["refuted"] < stats[q]["refuted"]
                  or stats[p]["tight"] > stats[q]["tight"]
                  or stats[p]["hits"] > stats[q]["hits"])
        return better and strict

    a("## Pareto view of the four arms")
    a("")
    a("Objectives: score (higher is better), refuted claims (lower is better), tight claims "
      "(SUPPORTED with margin 0, higher is better) and claims on an optimal din (higher is "
      "better). An arm is dominated when another arm is at least as good on all four and "
      "strictly better on at least one. With 5 samples per arm this is one observation, not "
      "a capability ranking.")
    a("")
    a("| arm | score | refuted | tight | on optimal din | dominated by |")
    a("| --- | --- | --- | --- | --- | --- |")
    for arm in arms:
        dom_by = [other for other in arms if other != arm and dominates(other, arm)]
        a("| %s | %.6g | %d | %d | %d | %s |"
          % (arm, stats[arm]["score"], stats[arm]["refuted"], stats[arm]["tight"],
             stats[arm]["hits"], ", ".join(dom_by) if dom_by else "none (on the frontier)"))
    a("")

    a("## Per-sample detail")
    a("")
    a("| arm | sample | type | din | k | verdict | score | margin |")
    a("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for x in verdicts:
        a("| %s | %s | %s | %s | %d | %s | %.6g | %s |"
          % (x["arm"], x["sample"], x["type"], " ".join(x["din"]), x["k"], x["verdict"],
             x["score"], x["margin"] if x["margin"] is not None else "n/a"))
    a("")

    if invalid:
        a("## Invalid claims")
        a("")
        for rec in invalid:
            a("- %s/%s: %s" % (rec.get("arm"), rec.get("sample"), rec.get("reason")))
        a("")

    a("## Session audit")
    a("")
    a("Model, provider and tool calls come from `results/session_audit.json`, which "
      "`tools/audit_sessions.py` derives from the sub-session logs (tool calls "
      "deduplicated by toolCallId).")
    a("")
    a("| arm | sample | session | model | provider | tool calls | tools | roles |")
    a("| --- | --- | --- | --- | --- | --- | --- | --- |")
    audit = {}
    audit_path = os.path.join(RESULTS, "session_audit.json")
    if os.path.exists(audit_path):
        with open(audit_path, encoding="utf-8") as fh:
            audit = json.load(fh)
    for arm, sample in samples:
        key = "%s_%s" % (arm, sample)
        info = audit.get(key) or {}
        sid = info.get("session_id")
        if info.get("log") is None:
            a("| %s | %s | %s | n/a | n/a | n/a | n/a | n/a |"
              % (arm, sample, sid or "n/a"))
            continue
        names = sorted({c["name"] for c in info.get("tool_calls", [])})
        a("| %s | %s | %s | %s | %s | %d | %s | %s |"
          % (arm, sample, sid, info.get("model"), info.get("provider"),
             info.get("tool_call_count", 0), ", ".join(names) or "-",
             json.dumps(info.get("roles", {}))))
    a("")

    with open(os.path.join(RESULTS, "summary.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines))
    print("wrote results/summary.md (%d verdicts, %d invalid)" % (len(verdicts), len(invalid)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
