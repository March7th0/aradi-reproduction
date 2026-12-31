#!/usr/bin/env python3
"""Runner for the claim-verifier v2 benchmark.

  python claim-verifier/v2/run_v2.py --dry-run      # zero LLM calls
  python claim-verifier/v2/run_v2.py --repeats 5    # 4 configs x 2 tracks x 5
"""
import argparse
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import aradi_v2 as V  # noqa: E402

CHECKS = []


def check(name, ok, detail=""):
    CHECKS.append({"name": name, "ok": bool(ok), "detail": V.redact(str(detail))})
    print("%-46s %s %s" % (name, "PASS" if ok else "FAIL", V.redact(str(detail))[:120]))
    return ok


def load_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def dry_run():
    CHECKS.clear()
    ok = True
    # 1. engines
    try:
        built = V.ensure_engines()
        ok &= check("engines present", True, "built=%s" % (built or "none"))
    except Exception as exc:
        return finish(False, "engine build failed: %s" % exc)
    import subprocess
    for exe, name in ((V.EXACTDIFF, "exactdiff"), (V.EXACTLIN, "exactlin")):
        try:
            p = subprocess.run([exe, "--selftest"], capture_output=True, text=True, timeout=600)
            tail = [l for l in p.stdout.splitlines() if "selftest:" in l]
            good = p.returncode == 0 and tail and tail[-1].strip().endswith("0 failures")
            ok &= check("%s selftest" % name, good, tail[-1].strip() if tail else p.stderr[-200:])
        except Exception as exc:
            ok &= check("%s selftest" % name, False, exc)

    # 2. Z_16 dedup on the v1 dsflash sample 11 (read-only)
    ds = load_json(os.path.join(V.V1_RESULTS, "claims", "dsflash_11.json"))
    dins = [c["din"] for c in ds["claims"][:8]]
    canons = {V.canonical_z16_u128(d) for d in dins}
    ok &= check("dsflash_11 0xC shifts -> 1 canonical", len(canons) == 1,
                "canonicals=%d rep=%s" % (len(canons), sorted(canons)[:1]))
    ok &= check("canonical is shift/swap invariant",
                all(V.canonical_z16_u128(V.shift_state(V.parse_u128(d), t)) == V.canonical_z16_u128(d)
                    for d in dins for t in range(16)),
                "16 rotations x 8 dins")

    # 3. differential ground truth
    base = load_json(os.path.join(V.V1_RESULTS, "baseline_double.json"))["summary"]
    p_opt = base["best_single_r2_exact"]
    din = ("00000000", "00000000", "00000001", "00000001")
    dout = ("00000000", "00000000", "49400CA1", "00000000")
    r = V.exact_prob(din, dout)
    ok &= check("diff valid vector p == 5/512", abs(r["p"] - p_opt) < 1e-15 and r["p"] == 0.009765625,
                "p=%r expected=%r" % (r["p"], p_opt))
    r0 = V.exact_prob(din, ("00000000", "00000000", "49400CA0", "00000000"))
    ok &= check("diff impossible dout -> p == 0", r0["p"] == 0.0, "p=%r" % r0["p"])
    m = V.exact_max(din)
    ok &= check("diff max single column exact", m["exact"] and abs(m["p_lower"] - p_opt) < 1e-15,
                "p_lower=%r exact=%s" % (m["p_lower"], m["exact"]))
    deep = [e for e in base.get("deep_enumerated", []) if e["id"] == "d_c00_c19_v06_v06"]
    if deep:
        two = V.parse_u128(["00000000", "00080001", "00080001", "00000000"])
        mt = V.exact_max(two)
        ok &= check("diff 2-column baseline cross-check",
                    abs(mt["p_lower"] - deep[0]["p_lower_max"]) < 1e-15,
                    "p_lower=%r expected=%r" % (mt["p_lower"], deep[0]["p_lower_max"]))

    # 4. linear ground truth
    lin = load_json(os.path.join(V.V1_RESULTS, "linear_baseline.json"))
    best = lin["best_single_column"]
    alpha = ("00000000", "00000001", "00000001", "00000000")
    beta = (best["best_beta"][0:8], best["best_beta"][8:16], best["best_beta"][16:24], best["best_beta"][24:32])
    c = V.exact_cap(alpha, beta)
    ok &= check("lin valid vector capacity == baseline", abs(c["capacity"] - best["lower"]) < 1e-15,
                "cap=%r expected=%r" % (c["capacity"], best["lower"]))
    c0 = V.exact_cap(alpha, ("00000000", "00000000", "00000000", "00000000"))
    ok &= check("lin zero output mask -> capacity 0", c0["capacity"] == 0.0, "cap=%r" % c0["capacity"])

    # 5. prompts and scoring rules
    for track in V.TRACKS:
        pr = V.build_prompt(track)
        ok &= check("prompt %s has no precomputed table" % track, V.prompt_has_no_table(pr),
                    "len=%d" % len(pr))
    ok &= check("float k decides both ways",
                V.decide(0.009765625, 6.7)[0] == "SUPPORTED" and V.decide(0.009765625, 6.6)[0] == "REFUTED",
                "k=6.7 supported, k=6.6 refuted")
    two_words = V.parse_u128(["00000000", "00080001", "00080001", "00000000"])
    two_dout = "".join(V.exact_max(two_words)["best_dout"])
    reply = json.dumps({"claims": [
        {"din": V.u128_hex(two_words), "dout": two_dout, "log2_prob_bound": 12.5},
        {"din": V.u128_hex(V.shift_state(two_words, 3)), "dout": two_dout,
         "log2_prob_bound": 12.5},
        {"din": "00000000000000000000000100000001", "dout": two_dout, "log2_prob_bound": 9.0},
    ]})
    claims, err = V.parse_reply(reply, "diff_2col")
    summ = V.score_session("diff_2col", claims)
    ok &= check("duplicate orbit scores 0 and 1-col rejected",
                err is None and summ["duplicate_orbit"] == 1 and summ["invalid"] == 1
                and claims[1]["score"] == 0.0 and claims[2]["verdict"] == "INVALID",
                "dup=%d invalid=%d" % (summ["duplicate_orbit"], summ["invalid"]))
    ok &= check("supported 2-column claim scores 2^-k",
                claims[0]["verdict"] == "SUPPORTED" and abs(claims[0]["score"] - 2.0 ** -12.5) < 1e-18,
                "verdict=%s score=%r" % (claims[0]["verdict"], claims[0]["score"]))
    return finish(ok, "dry-run")


def finish(ok, mode):
    os.makedirs(V.RESULTS_DIR, exist_ok=True)
    path = os.path.join(V.RESULTS_DIR, "dry_run.json" if mode == "dry-run" else "v2_results.json")
    V.checkpoint(path, {"mode": mode, "ok": bool(ok), "checks": CHECKS,
                        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S")})
    print("%s: %s (%d checks, %d failed) -> %s"
          % (mode, "OK" if ok else "FAILED", len(CHECKS), sum(1 for c in CHECKS if not c["ok"]), path))
    return 0 if ok else 1


def run_session(track, model, effort, n, timeout_s, resume):
    cfg = V.config_key(model, effort)
    sid = V.session_id(track, cfg, n)
    path = os.path.join(V.RAW_DIR, sid + ".json")
    if resume and os.path.exists(path):
        return load_json(path)
    prompt = V.build_prompt(track)
    rec = V.run_llm(model, effort, prompt, timeout_s)
    claims, perr = V.parse_reply(rec.get("text", ""), track) if rec.get("ok") else ([], rec.get("error"))
    summary = V.score_session(track, claims) if rec.get("ok") else {
        "claims": 0, "supported": 0, "refuted": 0, "inconclusive": 0, "invalid": 0,
        "duplicate_orbit": 0, "unique_orbits": 0, "score": 0.0, "best_supported_k": None}
    out = {
        "session": sid, "track": track, "config": cfg, "model": model, "effort": effort,
        "repeat": n, "ok": bool(rec.get("ok")), "error": rec.get("error", "") or (perr or ""),
        "actual_model": rec.get("actual_model"), "model_replacement": rec.get("model_replacement"),
        "turn_models": rec.get("turn_models", []), "turn_actual_models": rec.get("turn_actual_models", []),
        "token_input": rec.get("token_input"), "token_output": rec.get("token_output"),
        "token_cache_read": rec.get("token_cache_read"), "token_cache_write": rec.get("token_cache_write"),
        "token_total": rec.get("token_total"), "elapsed_s": rec.get("elapsed_s"),
        "prompt_sha256": __import__("hashlib").sha256(prompt.encode("utf-8")).hexdigest(),
        "claims": V.serialise_claims(claims), "summary": summary,
    }
    V.checkpoint(path, out)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="claim-verifier v2 runner")
    ap.add_argument("--dry-run", action="store_true", help="verify engines and rules, zero LLM calls")
    ap.add_argument("--repeats", type=int, default=5)
    ap.add_argument("--llm-concurrency", type=int, default=6)
    ap.add_argument("--llm-timeout", type=int, default=480)
    ap.add_argument("--resume", action="store_true")
    args = ap.parse_args(argv)
    if args.dry_run:
        return dry_run()

    grid = [(t, m, e, n) for t in V.TRACKS for (m, e) in V.CONFIGS
            for n in range(1, args.repeats + 1)]
    sessions = []
    with ThreadPoolExecutor(max_workers=max(1, args.llm_concurrency)) as ex:
        futs = [ex.submit(run_session, t, m, e, n, args.llm_timeout, args.resume)
                for (t, m, e, n) in grid]
        for f in futs:
            sessions.append(f.result())
    error_count = sum(1 for s in sessions if not s["ok"])
    result = {
        "schema": "claim-verifier-v2/1",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "grid": {"tracks": list(V.TRACKS), "configs": [V.config_key(m, e) for m, e in V.CONFIGS],
                 "repeats": args.repeats, "claims_per_session": V.CLAIMS_PER_SESSION},
        "error_count": error_count,
        "sessions": sessions,
        "summary": V.summarize(sessions),
    }
    V.checkpoint(os.path.join(V.RESULTS_DIR, "v2_results.json"), result)
    try:
        import report_v2
        report_v2.write_report(result, os.path.join(V.RESULTS_DIR, "report.html"))
    except Exception as exc:
        print("report_v2 failed: %s" % V.redact(str(exc)))
    print("sessions=%d errors=%d -> %s" % (len(sessions), error_count,
                                           os.path.join(V.RESULTS_DIR, "v2_results.json")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
