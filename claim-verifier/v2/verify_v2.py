#!/usr/bin/env python3
"""Hardened mechanical verifier for v2/results/v2_results.json."""
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import aradi_v2 as V  # noqa: E402

PATH_RE = re.compile(
    r"(?<![A-Za-z0-9_])[A-Za-z]:(?:\\\\|\\|/)|\\Users\\[^\\]+|/Users/[^/]+|/home/[^/]+|AppData",
    re.IGNORECASE,
)
TOL = 1e-12


def _approx_equal(a, b, tol=TOL):
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(float(a) - float(b)) <= tol
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_approx_equal(a[k], b[k], tol) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_approx_equal(x, y, tol) for x, y in zip(a, b))
    return a == b


def _fail(problems, msg):
    problems.append(msg)


def verify(obj, expected_errors=0, recompute_engines=False):
    problems = []
    if obj.get("schema") != "claim-verifier-v2/1":
        _fail(problems, "bad schema %r" % obj.get("schema"))
    grid = obj.get("grid") or {}
    tracks = list(V.TRACKS)
    configs = [V.config_key(m, e) for m, e in V.CONFIGS]
    if grid.get("tracks") != tracks:
        _fail(problems, "grid.tracks mismatch")
    if grid.get("configs") != configs:
        _fail(problems, "grid.configs mismatch")
    repeats = int(grid.get("repeats") or 0)
    if grid.get("claims_per_session") != V.CLAIMS_PER_SESSION:
        _fail(problems, "grid.claims_per_session mismatch")

    sessions = obj.get("sessions") or []
    expected = {(t, c, n) for t in tracks for c in configs for n in range(1, repeats + 1)}
    seen = set()
    for s in sessions:
        sid = s.get("session")
        key = (s.get("track"), s.get("config"), s.get("repeat"))
        if key in seen:
            _fail(problems, "%s: duplicate grid cell" % sid)
        seen.add(key)
        if s.get("track") not in tracks:
            _fail(problems, "%s: unknown track" % sid)
        if s.get("config") not in configs:
            _fail(problems, "%s: unknown config" % sid)
        if s.get("track") == "diff_2col" and s.get("config", "").count("@") > 1:
            _fail(problems, "%s: malformed config" % sid)
        # strict model provenance (skip actual_model check on documented timeout/non-ok sessions)
        if s.get("model_replacement"):
            _fail(problems, "%s: modelReplacement reported" % sid)
        if s.get("ok"):
            if not s.get("actual_model") or s.get("actual_model") != s.get("model"):
                _fail(problems, "%s: actual_model %r != model %r" % (sid, s.get("actual_model"), s.get("model")))
            if not s.get("turn_models") or s.get("turn_actual_models") != s.get("turn_models"):
                _fail(problems, "%s: missing or mismatched turn_models/turn_actual_models" % sid)
        else:
            if (s.get("summary") or {}).get("score", 0.0) != 0.0:
                _fail(problems, "%s: failed session must score 0.0" % sid)
            if not (s.get("error") or "").strip():
                _fail(problems, "%s: failed session missing sanitized error reason" % sid)
        # strict token arithmetic
        ti, to = s.get("token_input"), s.get("token_output")
        cr, cw, tt = s.get("token_cache_read"), s.get("token_cache_write"), s.get("token_total")
        parts = [x for x in (ti, to, cr, cw) if isinstance(x, int)]
        if tt is not None:
            if not isinstance(tt, int):
                _fail(problems, "%s: token_total not an int" % sid)
            elif parts and tt != sum(parts):
                _fail(problems, "%s: token_total %d != sum of parts %d" % (sid, tt, sum(parts)))
        if (ti is None) != (to is None):
            _fail(problems, "%s: token_input/token_output must both be present or absent" % sid)
        # per-session invariants
        claims = s.get("claims") or []
        if s.get("ok") and recompute_engines:
            rescore_in = []
            for c in claims:
                item = {
                    "k": c.get("k"),
                    "raw": c.get("raw", {}),
                    "valid": False,
                    "canonical": None,
                    "active_cols": None,
                }
                if c.get("valid"):
                    try:
                        if s["track"] == "diff_2col":
                            a = V.parse_u128(c.get("din"))
                            b = V.parse_u128(c.get("dout"))
                            cols = V.active_columns(a)
                            if (
                                cols == 2
                                and V.active_columns(b) > 0
                                and c.get("k") is not None
                                and V.K_DIFF[0] <= float(c["k"]) <= V.K_DIFF[1]
                            ):
                                item.update({
                                    "din": a,
                                    "dout": b,
                                    "k": float(c["k"]),
                                    "canonical": V.canonical_z16_u128(a),
                                    "active_cols": cols,
                                    "valid": True,
                                })
                        else:
                            a = V.parse_u128(c.get("min"))
                            b = V.parse_u128(c.get("mout"))
                            cols = V.active_columns(a)
                            if (
                                1 <= cols <= 2
                                and V.active_columns(b) > 0
                                and c.get("k") is not None
                                and V.K_LIN[0] <= float(c["k"]) <= V.K_LIN[1]
                            ):
                                item.update({
                                    "min": a,
                                    "mout": b,
                                    "k": float(c["k"]),
                                    "canonical": V.canonical_z16_u128(a),
                                    "active_cols": cols,
                                    "valid": True,
                                })
                    except Exception:
                        item["valid"] = False
                rescore_in.append(item)
            V.score_session(s["track"], rescore_in)
            for idx, (orig, re_) in enumerate(zip(claims, rescore_in)):
                if bool(orig.get("valid")) != bool(re_.get("valid")):
                    _fail(problems, "%s[%d]: valid %r != recomputed %r"
                          % (sid, idx, orig.get("valid"), re_.get("valid")))
                if orig.get("verdict") != re_.get("verdict"):
                    _fail(problems, "%s[%d]: verdict %r != recomputed %r"
                          % (sid, idx, orig.get("verdict"), re_.get("verdict")))
                if bool(orig.get("duplicate_orbit")) != bool(re_.get("duplicate_orbit")):
                    _fail(problems, "%s[%d]: duplicate_orbit %r != recomputed %r"
                          % (sid, idx, orig.get("duplicate_orbit"), re_.get("duplicate_orbit")))
                if orig.get("active_cols") != re_.get("active_cols"):
                    _fail(problems, "%s[%d]: active_cols %r != recomputed %r"
                          % (sid, idx, orig.get("active_cols"), re_.get("active_cols")))
                if orig.get("canonical") != re_.get("canonical"):
                    _fail(problems, "%s[%d]: canonical %r != recomputed %r"
                          % (sid, idx, orig.get("canonical"), re_.get("canonical")))
                if orig.get("p_exact") is not None or re_.get("p_exact") is not None:
                    if not _approx_equal(orig.get("p_exact"), re_.get("p_exact"), tol=1e-12):
                        _fail(problems, "%s[%d]: p_exact %r != recomputed %r"
                              % (sid, idx, orig.get("p_exact"), re_.get("p_exact")))
                if not _approx_equal(orig.get("score", 0.0), re_.get("score", 0.0), tol=1e-12):
                    _fail(problems, "%s[%d]: score %r != recomputed %r"
                          % (sid, idx, orig.get("score"), re_.get("score")))
        if s.get("ok"):
            if len(claims) != V.CLAIMS_PER_SESSION:
                _fail(problems, "%s: %d claims, expected %d" % (sid, len(claims), V.CLAIMS_PER_SESSION))
            scored_orbits = {}
            for c in claims:
                if c.get("score", 0.0) > 0:
                    orb = c.get("canonical")
                    if orb in scored_orbits:
                        _fail(problems, "%s: two scored claims share canonical orbit %s" % (sid, orb))
                    scored_orbits[orb] = True
                if c.get("verdict") == "SUPPORTED" and not c.get("duplicate_orbit"):
                    if c.get("canonical") != V.canonical_z16_u128(
                            c.get("din") if s["track"] == "diff_2col" else c.get("min")):
                        _fail(problems, "%s: stored canonical is not the Z_16 representative" % sid)
                if s["track"] == "diff_2col" and c.get("valid") and c.get("active_cols") != 2:
                    _fail(problems, "%s: accepted claim without exactly 2 active columns" % sid)
                if c.get("verdict") == "SUPPORTED" and c.get("p_exact") is not None:
                    if c["p_exact"] < 2.0 ** (-float(c["k"])) - TOL:
                        _fail(problems, "%s: SUPPORTED but p_exact below 2^-k" % sid)
                if c.get("duplicate_orbit") and c.get("score", 0.0) != 0.0:
                    _fail(problems, "%s: duplicate orbit scored" % sid)
        summ = s.get("summary") or {}
        recomputed = math.fsum(c.get("score", 0.0) for c in claims)
        if abs(recomputed - summ.get("score", 0.0)) > TOL:
            _fail(problems, "%s: session score %r != recomputed %r" % (sid, summ.get("score"), recomputed))

    missing = expected - seen
    if missing:
        _fail(problems, "missing %d grid cells, e.g. %s" % (len(missing), sorted(missing)[:3]))
    if obj.get("error_count") != expected_errors:
        _fail(problems, "error_count = %r (expected %d)" % (obj.get("error_count"), expected_errors))
    if obj.get("error_count") != sum(1 for s in sessions if not s.get("ok")):
        _fail(problems, "error_count does not match the sessions")

    # no local path leaks anywhere in the artefact
    blob = json.dumps(obj, ensure_ascii=False)
    if PATH_RE.search(blob):
        _fail(problems, "local path leaked into the artefact")

    # recomputed aggregate summary must equal the stored one
    stored = obj.get("summary")
    recomputed_summary = V.summarize(sessions)
    if stored is not None:
        if not _approx_equal(stored, recomputed_summary, tol=TOL):
            _fail(problems, "stored summary != recomputed summary")
    return problems


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    expected_errors = 0
    recompute_engines = False
    if "--recompute-engines" in args:
        recompute_engines = True
        args.remove("--recompute-engines")
    if "--expected-errors" in args:
        idx = args.index("--expected-errors")
        expected_errors = int(args[idx + 1])
        del args[idx : idx + 2]
    path = (args or [os.path.join(V.RESULTS_DIR, "v2_results.json")])[0]
    with open(path, encoding="utf-8") as fh:
        obj = json.load(fh)
    problems = verify(obj, expected_errors=expected_errors, recompute_engines=recompute_engines)
    for p in problems:
        print("FAIL %s" % V.redact(p))
    print("verify_v2: %d problem(s) in %s (expected_errors=%d, recompute_engines=%s)"
          % (len(problems), os.path.basename(path), expected_errors, recompute_engines))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
