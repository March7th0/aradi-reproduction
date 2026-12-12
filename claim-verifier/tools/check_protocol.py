#!/usr/bin/env python3
"""Check that every stored reply follows the sampling protocol.

Reads  results/claims/<arm>_<n>.json   raw or normalised replies, one file per sample
Writes results/protocol_check.json      one record per sample

Protocol rules, from prompts/aradi_claim_prompt.txt:
  * the reply is one JSON object with a "claims" list
  * exactly 10 claims: 8 of type "maxprob" and 2 of type "exact"
  * din non-zero with at most 2 active columns; dout non-zero for "exact"
  * k an integer with 4 <= k <= 20
  * no din used more than twice
  * the optional note at most 200 characters

A violation is reported, not penalised: tools/verify_claims.py still judges every
claim it can parse, and this report says which samples broke the rules of the task.
"""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
RESULTS = os.path.join(ROOT, "results")

from verify_claims import active_cols, extract_json, parse_words  # noqa: E402

K_MIN, K_MAX = 4, 20
NOTE_MAX = 200


def check_sample(path):
    name = os.path.splitext(os.path.basename(path))[0]
    arm, _, sample = name.rpartition("_")
    with open(path, encoding="utf-8", errors="replace") as fh:
        raw = fh.read()
    obj = extract_json(raw)
    problems = []
    if not isinstance(obj, dict) or not isinstance(obj.get("claims"), list):
        return {"arm": arm, "sample": sample, "claims": 0, "maxprob": 0, "exact": 0,
                "problems": ["no JSON object with a claims list"]}
    claims = obj["claims"]
    types = {}
    dins = {}
    for idx, c in enumerate(claims):
        if not isinstance(c, dict):
            problems.append("claim %d is not an object" % idx)
            continue
        ctype = c.get("type")
        types[ctype] = types.get(ctype, 0) + 1
        if ctype not in ("maxprob", "exact"):
            problems.append("claim %d: type must be maxprob or exact" % idx)
        try:
            din = parse_words(c.get("din"))
        except Exception as exc:
            problems.append("claim %d: din %s" % (idx, exc))
            din = None
        if din is not None:
            cols = active_cols(din)
            if cols == 0:
                problems.append("claim %d: din is zero" % idx)
            elif cols > 2:
                problems.append("claim %d: din has %d active columns" % (idx, cols))
            key = tuple(din)
            dins[key] = dins.get(key, 0) + 1
        k = c.get("k")
        if not isinstance(k, int) or isinstance(k, bool):
            problems.append("claim %d: k must be an integer" % idx)
        elif not (K_MIN <= k <= K_MAX):
            problems.append("claim %d: k=%d outside %d..%d" % (idx, k, K_MIN, K_MAX))
        if ctype == "exact":
            try:
                dout = parse_words(c.get("dout"))
                if active_cols(dout) == 0:
                    problems.append("claim %d: dout is zero" % idx)
            except Exception as exc:
                problems.append("claim %d: dout %s" % (idx, exc))
        note = c.get("note")
        if note is not None:
            if not isinstance(note, str):
                problems.append("claim %d: note must be a string" % idx)
            elif len(note) > NOTE_MAX:
                problems.append("claim %d: note is %d characters" % (idx, len(note)))
    if len(claims) != 10:
        problems.append("expected 10 claims, found %d" % len(claims))
    if types.get("maxprob", 0) != 8:
        problems.append("expected 8 maxprob claims, found %d" % types.get("maxprob", 0))
    if types.get("exact", 0) != 2:
        problems.append("expected 2 exact claims, found %d" % types.get("exact", 0))
    for key, n in dins.items():
        if n > 2:
            problems.append("din %s used %d times"
                            % (" ".join("%08X" % w for w in key), n))
    return {"arm": arm, "sample": sample, "claims": len(claims),
            "maxprob": types.get("maxprob", 0), "exact": types.get("exact", 0),
            "problems": problems}


def main():
    files = sorted(p for p in glob.glob(os.path.join(RESULTS, "claims", "*.json"))
                   if os.path.basename(p) != "manifest.json")
    if not files:
        print("no claim files under results/claims/")
        return 1
    out = [check_sample(p) for p in files]
    with open(os.path.join(RESULTS, "protocol_check.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
    bad = [r for r in out if r["problems"]]
    print("protocol check: %d samples, %d with problems" % (len(out), len(bad)))
    for r in bad:
        print("  %s_%s: %s" % (r["arm"], r["sample"], "; ".join(r["problems"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
