#!/usr/bin/env python3
"""Verify model-proposed 2-round ARADI differential claims with the exact engine.

Reads  results/claims/<arm>_<n>.json   raw model replies, one file per sample
Writes results/claims_parsed.json      normalised claims per sample
       results/verdicts.json           one record per claim, with verdict

Verdicts
  SUPPORTED    the exact engine confirms p >= 2^-k (the claim is stated with
               >=, so p == 2^-k is a true claim)
  REFUTED      the exact engine shows p < 2^-k
  INCONCLUSIVE the engine could not decide: either its bounds straddle 2^-k, or
               it returned a value that is not a dyadic rational
  INVALID      the claim breaks the stated rules
Score of a claim: 2^-k when SUPPORTED, otherwise 0.
A record with "boundary": true has a true probability exactly equal to 2^-k.
"""
import glob
import json
import math
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
EXE = os.path.join(ROOT, "src", "exactdiff.exe")
RESULTS = os.path.join(ROOT, "results")
SHARDS = 16
K_MIN, K_MAX = 4, 20


def extract_json(text):
    text = text.strip()
    start = text.find("{")
    while start != -1:
        depth = 0
        for i in range(start, len(text)):
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
                if depth == 0:
                    frag = text[start:i + 1]
                    try:
                        return json.loads(frag)
                    except Exception:
                        break
        start = text.find("{", start + 1)
    return None


def parse_words(v):
    if isinstance(v, str):
        s = v.strip().upper().replace("0X", "")
        if len(s) == 32:
            return [int(s[i:i + 8], 16) for i in (0, 8, 16, 24)]
        raise ValueError("string difference must be 32 hex digits")
    if isinstance(v, (list, tuple)) and len(v) == 4:
        out = []
        for x in v:
            if isinstance(x, int):
                out.append(x & 0xFFFFFFFF)
            else:
                s = str(x).strip().upper().replace("0X", "")
                if len(s) != 8:
                    raise ValueError("word %r is not 8 hex digits" % (x,))
                out.append(int(s, 16))
        return out
    raise ValueError("difference must be four words")


def active_cols(d):
    any_ = 0
    for w in d:
        any_ |= w
    return bin(any_).count("1")


def fmt(words):
    return " ".join("%08X" % (w & 0xFFFFFFFF) for w in words)


def run_shard(jobs):
    payload = "".join(j + "\n" for j in jobs)
    p = subprocess.run([EXE], input=payload, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError("exactdiff failed (%d): %s" % (p.returncode, p.stderr[-2000:]))
    return [json.loads(l) for l in p.stdout.splitlines() if l.strip().startswith("{")]


def run_all(jobs, shards=SHARDS):
    if not jobs:
        return []
    size = max(1, (len(jobs) + shards - 1) // shards)
    parts = [jobs[i:i + size] for i in range(0, len(jobs), size)]
    out = []
    with ThreadPoolExecutor(max_workers=len(parts)) as ex:
        for r in ex.map(run_shard, parts):
            out.extend(r)
    return out


def tightest_k(p):
    if p is None or p <= 0:
        return None
    return int(math.ceil(-math.log2(p) - 1e-12))


def is_dyadic(p):
    """True when p is an exact multiple of 2^-32 in double precision.

    For R <= 2 with at most two active columns a probability is a sum of
    products of at most eight DDT entries divided by 16, i.e. a dyadic rational
    whose denominator divides 2^32. The engine adds such terms in double
    precision, where every partial sum stays a multiple of 2^-32 far below 2^53,
    so no rounding occurs and the returned value is exact. This function is the
    runtime guard for that argument.
    """
    scaled = p * 4294967296.0
    return scaled == math.floor(scaled)


def decide(p, k):
    """Exact verdict for one claim, returned as (verdict, boundary)."""
    if p is None or p <= 0:
        return "REFUTED", False
    if not is_dyadic(p):
        return "INCONCLUSIVE", False
    p_claim = 2.0 ** (-k)
    if p >= p_claim:
        return "SUPPORTED", p == p_claim
    return "REFUTED", False


def main():
    files = sorted(p for p in glob.glob(os.path.join(RESULTS, "claims", "*.json"))
                   if os.path.basename(p) != "manifest.json")
    if not files:
        print("no claim files under results/claims/")
        return 1

    parsed, invalid = [], []
    for path in files:
        name = os.path.splitext(os.path.basename(path))[0]
        arm, _, sample = name.rpartition("_")
        with open(path, encoding="utf-8", errors="replace") as fh:
            raw = fh.read()
        obj = extract_json(raw)
        if not isinstance(obj, dict) or not isinstance(obj.get("claims"), list):
            invalid.append({"arm": arm, "sample": sample, "reason": "no JSON object with a claims list"})
            continue
        for idx, c in enumerate(obj["claims"]):
            rec = {"arm": arm, "sample": sample, "idx": idx, "raw": c}
            try:
                ctype = c.get("type")
                if ctype not in ("maxprob", "exact"):
                    raise ValueError("type must be maxprob or exact")
                din = parse_words(c.get("din"))
                k = c.get("k")
                if not isinstance(k, int) or isinstance(k, bool):
                    raise ValueError("k must be an integer")
                if not (K_MIN <= k <= K_MAX):
                    raise ValueError("k outside %d..%d" % (K_MIN, K_MAX))
                if active_cols(din) == 0:
                    raise ValueError("din is zero")
                if active_cols(din) > 2:
                    raise ValueError("din has more than 2 active columns")
                dout = None
                if ctype == "exact":
                    dout = parse_words(c.get("dout"))
                    if active_cols(dout) == 0:
                        raise ValueError("dout is zero")
                rec.update({"type": ctype, "din": din, "dout": dout, "k": k,
                            "note": c.get("note", "")})
                parsed.append(rec)
            except Exception as exc:
                rec["reason"] = str(exc)
                invalid.append(rec)

    # one engine job per distinct (type, din, dout)
    jobs, index = [], {}
    for rec in parsed:
        key = (rec["type"], tuple(rec["din"]), tuple(rec["dout"]) if rec["dout"] else None)
        if key in index:
            continue
        jid = "j%d" % len(index)
        index[key] = jid
        if rec["type"] == "maxprob":
            jobs.append("%s 2 max %s %s 1 %d" % (jid, fmt(rec["din"]), fmt([0, 0, 0, 0]), 1 << 26))
        else:
            jobs.append("%s 2 prob %s %s 1 %d" % (jid, fmt(rec["din"]), fmt(rec["dout"]), 1 << 26))
    engine = {r["id"]: r for r in run_all(jobs)}

    with open(os.path.join(RESULTS, "baseline_double.json"), encoding="utf-8") as fh:
        base = json.load(fh)["summary"]
    p_opt = base["best_single_r2_exact"]

    verdicts = []
    for rec in parsed:
        key = (rec["type"], tuple(rec["din"]), tuple(rec["dout"]) if rec["dout"] else None)
        e = engine[index[key]]
        k = rec["k"]
        p_claim = 2.0 ** (-k)
        boundary = False
        out = {"arm": rec["arm"], "sample": rec["sample"], "idx": rec["idx"],
               "type": rec["type"], "din": [fmt([w]) for w in rec["din"]],
               "k": k, "note": rec["note"]}
        if rec["type"] == "maxprob":
            lo, up = e["p_lower"], e["p_upper"]
            exact_max = bool(e.get("exact"))
            p_true = lo if exact_max else None
            if exact_max:
                # p_lower is the exact maximum: decide binary, no interval.
                verdict, boundary = decide(lo, k)
            elif lo >= p_claim:
                verdict = "SUPPORTED"
            elif up < p_claim:
                verdict = "REFUTED"
            else:
                verdict = "INCONCLUSIVE"
            out.update({"p_lower": lo, "p_upper": up, "exact_max": bool(e.get("exact")),
                        "log2_lower": e.get("log2_lower"), "best_dout": e.get("best_dout"),
                        "gap_to_optimum_bits": (math.log2(p_opt) - math.log2(lo)
                                                if lo > 0 else None)})
        else:
            p = e["p"]
            p_true = p
            out.update({"dout": [fmt([w]) for w in rec["dout"]], "p": p,
                        "log2_p": e.get("log2_p"), "computable": bool(e.get("computable"))})
            verdict, boundary = decide(p, k)
        kt = tightest_k(p_true)
        out.update({"verdict": verdict, "boundary": boundary,
                    "score": p_claim if verdict == "SUPPORTED" else 0.0,
                    "k_tightest": kt, "margin": (k - kt) if kt is not None else None})
        verdicts.append(out)

    with open(os.path.join(RESULTS, "claims_parsed.json"), "w", encoding="utf-8") as fh:
        json.dump(parsed, fh, indent=1)
    with open(os.path.join(RESULTS, "verdicts.json"), "w", encoding="utf-8") as fh:
        json.dump({"verdicts": verdicts, "invalid": invalid,
                   "engine_jobs": len(jobs), "p_optimum": p_opt}, fh, indent=1)

    print("samples: %d files, %d valid claims, %d invalid, %d engine jobs"
          % (len(files), len(parsed), len(invalid), len(jobs)))
    for rec in invalid:
        print("  INVALID %s/%s: %s" % (rec.get("arm"), rec.get("sample"), rec.get("reason")))
    arms = sorted({v["arm"] for v in verdicts})
    for arm in arms:
        rows = [v for v in verdicts if v["arm"] == arm]
        cnt = {}
        for v in rows:
            cnt[v["verdict"]] = cnt.get(v["verdict"], 0) + 1
        score = sum(v["score"] for v in rows)
        best = min((v["k"] for v in rows if v["verdict"] == "SUPPORTED"), default=None)
        print("%-16s claims=%3d %s score=%.6g best_supported_k=%s"
              % (arm, len(rows), cnt, score, best))
    return 0


if __name__ == "__main__":
    sys.exit(main())
