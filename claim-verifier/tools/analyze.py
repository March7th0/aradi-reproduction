#!/usr/bin/env python3
"""Aggregate the claim-verifier experiment into results/summary.md.

Inputs : results/verdicts.json, results/baseline_single.json,
         results/baseline_double.json, results/validation.json,
         results/claims/<arm>_<n>.json
Output : results/summary.md

Flags  : --exclude a_1,b_2   drop those samples (arm_number) from every table
         --out PATH           write somewhere else, so a sensitivity run does not
                              overwrite the main summary
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
RESULTS = os.path.join(ROOT, "results")


def parse_words(ws):
    return tuple(int(w, 16) for w in ws)


def rot16_halves(w, t):
    """Simultaneous 16-bit cyclic left shift of both halves (ARADI Z_16 symmetry)."""
    t &= 15
    if t == 0:
        return w & 0xFFFFFFFF
    u = (w >> 16) & 0xFFFF
    l = w & 0xFFFF
    ru = ((u << t) | (u >> (16 - t))) & 0xFFFF
    rl = ((l << t) | (l >> (16 - t))) & 0xFFFF
    return (ru << 16) | rl


def shift_state(st, t):
    return tuple(rot16_halves(w, t) for w in st)


def canon_z16_din(st):
    return min(shift_state(st, t) for t in range(16))


def canon_z16_pair(st1, st2):
    return min((shift_state(st1, t), shift_state(st2, t)) for t in range(16))


def active_col_list(st):
    cols = []
    for c in range(32):
        v = (((st[0] >> c) & 1) | (((st[1] >> c) & 1) << 1) |
             (((st[2] >> c) & 1) << 2) | (((st[3] >> c) & 1) << 3))
        if v:
            cols.append((c, v))
    return cols


def claim_orbit_key(x):
    din = parse_words(x["din"])
    if x["type"] == "maxprob":
        return ("maxprob", canon_z16_din(din))
    return ("exact", canon_z16_pair(din, parse_words(x["dout"])))


def claim_val_equiv_key(x):
    """Coarser equivalence: collapses all 32 single-column shifts of the same 4-bit
    value for maxprob (identical 2-round maxprob across both 16-bit halves), while
    keeping exact Z_16 shift-orbit deduplication for 2-column and exact claims."""
    din = parse_words(x["din"])
    cols = active_col_list(din)
    if x["type"] == "maxprob" and len(cols) == 1:
        return ("maxprob_1col_val", cols[0][1])
    return claim_orbit_key(x)


def load(name):
    with open(os.path.join(RESULTS, name), encoding="utf-8") as fh:
        return json.load(fh)


def parse_args(argv):
    exclude = set()
    out_path = os.path.join(RESULTS, "summary.md")
    i = 0
    while i < len(argv):
        if argv[i] == "--exclude" and i + 1 < len(argv):
            for key in argv[i + 1].split(","):
                key = key.strip()
                if key:
                    exclude.add(key)
            i += 2
        elif argv[i] == "--out" and i + 1 < len(argv):
            out_path = argv[i + 1]
            i += 2
        else:
            i += 1
    return exclude, out_path


def main():
    exclude, out_path = parse_args(sys.argv[1:])
    v = load("verdicts.json")
    verdicts = [x for x in v["verdicts"]
                if ("%s_%s" % (x["arm"], x["sample"])) not in exclude]
    invalid = [x for x in v["invalid"]
               if ("%s_%s" % (x.get("arm"), x.get("sample"))) not in exclude]
    single = load("baseline_single.json")
    dbl = load("baseline_double.json")["summary"]
    val = load("validation.json")

    arms = sorted({x["arm"] for x in verdicts})
    samples = sorted({(x["arm"], x["sample"]) for x in verdicts})

    lines = []
    a = lines.append
    a("# ARADI claim-verifier: results")
    a("")
    if exclude:
        a("Excluded samples: %s." % ", ".join(sorted(exclude)))
        a("")
    counts_early = {arm: len({x["sample"] for x in verdicts if x["arm"] == arm})
                    for arm in arms}
    if len(set(counts_early.values())) > 1:
        a("> Arm sample counts differ in this file (%s), so the score column is a sum over a "
          "different number of claims per arm and must not be compared across arms here. "
          "Compare each arm with the main summary instead."
          % ", ".join("%s %d" % (arm, counts_early[arm]) for arm in arms))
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
    a("Score = sum of 2^-k over the supported claims of the arm; a refuted or inconclusive "
      "claim scores 0. It is a sum, not a mean, so arms with different sample counts are "
      "not comparable on it.")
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

    per_arm = {arm: len({x["sample"] for x in verdicts if x["arm"] == arm}) for arm in arms}
    a("## Pareto view of the %d arms" % len(arms))
    a("")
    a("Objectives: score (higher is better), refuted claims (lower is better), tight claims "
      "(SUPPORTED with margin 0, higher is better) and claims on an optimal din (higher is "
      "better). An arm is dominated when another arm is at least as good on all four and "
      "strictly better on at least one. Score is a sum over claims, so the comparison only "
      "means something when the arms have the same number of samples (%s here). Even then it "
      "is one observation on one task, not a capability ranking."
      % ", ".join("%s %d" % (arm, per_arm[arm]) for arm in arms))
    a("")
    a("| arm | score | refuted | tight | on optimal din | dominated by |")
    a("| --- | --- | --- | --- | --- | --- |")
    for arm in arms:
        dom_by = [other for other in arms if other != arm and dominates(other, arm)]
        a("| %s | %.6g | %d | %d | %d | %s |"
          % (arm, stats[arm]["score"], stats[arm]["refuted"], stats[arm]["tight"],
             stats[arm]["hits"], ", ".join(dom_by) if dom_by else "none (on the frontier)"))
    a("")

    # Sanity-check Z_16 symmetry invariance on the verified dataset itself.
    orb_prob_check = {}
    for x in verdicts:
        k_orb = claim_orbit_key(x)
        p_val = x.get("p_lower") if x["type"] == "maxprob" else x.get("p")
        if p_val is not None:
            if k_orb in orb_prob_check:
                assert abs(orb_prob_check[k_orb] - p_val) < 1e-15, (
                    "Z_16 invariance check failed for %r: %r vs %r"
                    % (k_orb, orb_prob_check[k_orb], p_val))
            else:
                orb_prob_check[k_orb] = p_val

    diag = {}
    for arm in arms:
        rows = [x for x in verdicts if x["arm"] == arm]
        arm_samples = sorted({x["sample"] for x in rows})
        z16_unique_sum = 0
        z16_dups = 0
        z16_score = 0.0
        val_unique_sum = 0
        val_score = 0.0
        for s in arm_samples:
            srows = [x for x in rows if x["sample"] == s]
            seen_z16 = {}
            seen_val = {}
            for x in srows:
                kz = claim_orbit_key(x)
                if kz in seen_z16:
                    z16_dups += 1
                    if x["score"] > seen_z16[kz]:
                        seen_z16[kz] = x["score"]
                else:
                    seen_z16[kz] = x["score"]
                kv = claim_val_equiv_key(x)
                if kv not in seen_val or x["score"] > seen_val[kv]:
                    seen_val[kv] = x["score"]
            z16_unique_sum += len(seen_z16)
            z16_score += sum(seen_z16.values())
            val_unique_sum += len(seen_val)
            val_score += sum(seen_val.values())

        arm_orbs_all = set()
        arm_orbs_sup = set()
        two_col_all = 0
        two_col_sup = 0
        two_col_orbs = set()
        mp_all = mp_sup = ex_all = ex_sup = ex_p0 = 0
        for x in rows:
            din = parse_words(x["din"])
            cols = active_col_list(din)
            kz = claim_orbit_key(x)
            arm_orbs_all.add(kz)
            if x["verdict"] == "SUPPORTED":
                arm_orbs_sup.add(kz)
            if len(cols) == 2:
                two_col_all += 1
                two_col_orbs.add(kz)
                if x["verdict"] == "SUPPORTED":
                    two_col_sup += 1
            if x["type"] == "maxprob":
                mp_all += 1
                if x["verdict"] == "SUPPORTED":
                    mp_sup += 1
            else:
                ex_all += 1
                if x["verdict"] == "SUPPORTED":
                    ex_sup += 1
                elif x.get("p") == 0:
                    ex_p0 += 1

        diag[arm] = {
            "raw_score": stats[arm]["score"],
            "z16_score": z16_score,
            "z16_dups": z16_dups,
            "z16_unique_sum": z16_unique_sum,
            "val_score": val_score,
            "val_unique_sum": val_unique_sum,
            "arm_orbs_all": len(arm_orbs_all),
            "arm_orbs_sup": len(arm_orbs_sup),
            "two_col_all": two_col_all,
            "two_col_sup": two_col_sup,
            "two_col_orbs": len(two_col_orbs),
            "mp_all": mp_all,
            "mp_sup": mp_sup,
            "ex_all": ex_all,
            "ex_sup": ex_sup,
            "ex_p0": ex_p0,
            "refuted": stats[arm]["refuted"],
        }

    def diag_dominates(p, q):
        better = (diag[p]["z16_score"] >= diag[q]["z16_score"]
                  and diag[p]["refuted"] <= diag[q]["refuted"]
                  and diag[p]["arm_orbs_sup"] >= diag[q]["arm_orbs_sup"]
                  and diag[p]["two_col_sup"] >= diag[q]["two_col_sup"])
        strict = (diag[p]["z16_score"] > diag[q]["z16_score"]
                  or diag[p]["refuted"] < diag[q]["refuted"]
                  or diag[p]["arm_orbs_sup"] > diag[q]["arm_orbs_sup"]
                  or diag[p]["two_col_sup"] > diag[q]["two_col_sup"])
        return better and strict

    a("## Post-hoc diagnostic: Z_16 shift-orbit deduplication & claim anatomy")
    a("")
    a("Because ARADI's linear layer L_j commutes with simultaneous 16-bit cyclic shifts of the "
      "upper and lower half-words (a Z_16 symmetry verified with 0 discrepancy across all %d "
      "claims here), shifting one single-column difference to another column yields an "
      "identical differential probability without new reasoning. The v1 protocol only capped "
      "exact `din` reuse (<=2) and did not deduplicate Z_16 shift orbits. The diagnostic table "
      "below re-evaluates the exact same stored verdicts without altering the raw v1 records:"
      % len(verdicts))
    a("")
    a("- **Z_16-dedup score**: within each sample, claims in the same Z_16 shift orbit count "
      "once (keeping the highest supported score in that orbit).")
    a("- **1-col value-equiv score**: further collapses single-column `maxprob` claims that "
      "share the same 4-bit column value across all 32 columns (identical 2-round maxprob).")
    a("")
    a("| arm | raw score | Z_16-dedup score | within-sample Z_16 dups | 1-col value-equiv score "
      "| arm-wide Z_16 orbits (sup) | 2-col claims (sup) | maxprob sup | exact sup (p=0 ref) |")
    a("| --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for arm in arms:
        d = diag[arm]
        a("| %s | %.6g | %.6g | %d | %.6g | %d (%d) | %d (%d) | %d/%d | %d/%d (%d) |"
          % (arm, d["raw_score"], d["z16_score"], d["z16_dups"], d["val_score"],
             d["arm_orbs_all"], d["arm_orbs_sup"], d["two_col_all"], d["two_col_sup"],
             d["mp_sup"], d["mp_all"], d["ex_sup"], d["ex_all"], d["ex_p0"]))
    a("")
    a("Post-hoc Pareto view with shift-deduplicated objectives (Z_16-dedup score higher, "
      "refuted lower, arm-wide supported Z_16 orbits higher, supported 2-col claims higher):")
    a("")
    a("| arm | Z_16-dedup score | refuted | arm-wide sup Z_16 orbits | sup 2-col claims | dominated by |")
    a("| --- | --- | --- | --- | --- | --- |")
    for arm in arms:
        d = diag[arm]
        dom_by = [other for other in arms if other != arm and diag_dominates(other, arm)]
        a("| %s | %.6g | %d | %d | %d | %s |"
          % (arm, d["z16_score"], d["refuted"], d["arm_orbs_sup"], d["two_col_sup"],
             ", ".join(dom_by) if dom_by else "none (on the frontier)"))
    a("")

    proto_path = os.path.join(RESULTS, "protocol_check.json")
    if os.path.exists(proto_path):
        with open(proto_path, encoding="utf-8") as fh:
            proto = json.load(fh)
        proto = [r for r in proto
                 if ("%s_%s" % (r.get("arm"), r.get("sample"))) not in exclude]
        bad = [r for r in proto if r.get("problems")]
        a("## Sampling protocol check")
        a("")
        a("%d samples checked, %d with protocol problems (ten claims, eight maxprob and two "
          "exact, k in 4..20, at most two active columns, no din more than twice, note at "
          "most 200 characters)." % (len(proto), len(bad)))
        a("")
        for r in bad:
            a("- %s_%s: %s" % (r["arm"], r["sample"], "; ".join(r["problems"])))
        if bad:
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

    with open(out_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines))
    print("wrote %s (%d verdicts, %d invalid, %d excluded)"
          % (out_path, len(verdicts), len(invalid), len(exclude)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
