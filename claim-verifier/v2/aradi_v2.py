#!/usr/bin/env python3
"""claim-verifier v2 -- Z16-canonical, continuous-k, two-track ARADI claim benchmark.

Pure Python stdlib. Wraps the existing v1 engines ../src/exactdiff.exe and
../src/exactlin.exe (never modifies them). Fixes the v1 design flaws documented
in ../BENCHMARK.md section 6:

  * exact Z_16 column-shift canonicalisation (kills shift-replay reward hacking),
  * continuous float k (kills the integer-k saturation plateau),
  * Track A demands exactly 2 active columns (kills the single-column plateau),
  * Track B adds a genuine linear-capacity track,
  * prompts carry NO precomputed difference/correlation table.
"""
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
SRC = os.path.join(ROOT, "src")
_EXE_EXT = ".exe" if os.name == "nt" else ""
EXACTDIFF = os.path.join(SRC, "exactdiff" + _EXE_EXT)
EXACTLIN = os.path.join(SRC, "exactlin" + _EXE_EXT)
V1_RESULTS = os.path.join(ROOT, "results")
RESULTS_DIR = os.path.join(HERE, "results")
RAW_DIR = os.path.join(RESULTS_DIR, "raw")

MASK32 = 0xFFFFFFFF
MAXSTATES = 1 << 26
CLAIMS_PER_SESSION = 6
K_DIFF = (4.0, 20.0)
K_LIN = (4.0, 24.0)
TRACKS = ("diff_2col", "lin_2col")
CONFIGS = (
    ("minimax/MiniMax-M4", "max"),
    ("minimax/MiniMax-M4", "high"),
    ("minimax/MiniMax-M4", "low"),
    ("minimax/MiniMax-M3.1-Flash", None),
)
MCODE_BIN = os.environ.get("MCODE_BIN", "mcode")
NL = chr(10)
BS = chr(92)
_PATH_RE = re.compile("[A-Za-z]:" + re.escape(BS) + "[^ " + chr(9) + NL + "]*")


# ---------------------------------------------------------------- ARADI spec
def _sbox_table():
    out = []
    for u in range(16):
        w, x, y, z = u & 1, (u >> 1) & 1, (u >> 2) & 1, (u >> 3) & 1
        x ^= w & y
        z ^= x & y
        y ^= w & z
        w ^= x & z
        out.append(w | (x << 1) | (y << 2) | (z << 3))
    return tuple(out)


SBOX = _sbox_table()


def parse_u128(v):
    """Accept a 32-hex-digit string or four 8-hex-digit words; return a 4-tuple."""
    if isinstance(v, str):
        s = v.strip().upper().replace("0X", "")
        if len(s) != 32:
            raise ValueError("a 128-bit value needs 32 hex digits")
        return tuple(int(s[i:i + 8], 16) for i in (0, 8, 16, 24))
    if isinstance(v, (list, tuple)) and len(v) == 4:
        out = []
        for x in v:
            if isinstance(x, bool):
                raise ValueError("word must be hex or int")
            if isinstance(x, int):
                out.append(x & MASK32)
                continue
            s = str(x).strip().upper().replace("0X", "")
            if len(s) != 8:
                raise ValueError("each word needs 8 hex digits")
            out.append(int(s, 16))
        return tuple(out)
    raise ValueError("expected 32 hex digits or four 8-hex-digit words")


def u128_hex(words):
    return "%08X%08X%08X%08X" % tuple(w & MASK32 for w in words)


def col_value(words, b):
    return (((words[0] >> b) & 1) | (((words[1] >> b) & 1) << 1)
            | (((words[2] >> b) & 1) << 2) | (((words[3] >> b) & 1) << 3))


def active_col_list(words):
    return [(b, col_value(words, b)) for b in range(32) if col_value(words, b)]


def active_columns(words):
    return len(active_col_list(words))


# ------------------------------------------------- Z_16 canonical deduplication
def _rol16(x, t):
    t &= 15
    x &= 0xFFFF
    return ((x << t) | (x >> (16 - t))) & 0xFFFF if t else x


def rot16_halves(w, t):
    """Simultaneous 16-bit cyclic left shift of both half-words (ARADI Z_16)."""
    return (((_rol16((w >> 16) & 0xFFFF, t) << 16) | _rol16(w & 0xFFFF, t)) & MASK32)


def shift_state(words, t):
    return tuple(rot16_halves(w, t) for w in words)


def half_swap_state(words):
    """Column c <-> c+16 on every word (u and l halves exchanged)."""
    return tuple((((w & 0xFFFF) << 16) | ((w >> 16) & 0xFFFF)) & MASK32 for w in words)


def z16_orbit(words):
    """All representatives of the column-shift class: 16 rotations x optional half-swap.

    The diagonal Z_16 rotation is an exact symmetry of every ARADI linear layer
    (rotl16 commutes with L_j). The half-swap is the coarser column c <-> c+16
    equivalence that v1 documented as probability-preserving for the claimed
    quantities; it is included so that a shifted or half-mirrored replay of the
    same idea can never earn a second point. Merging is conservative: within an
    orbit only the best supported claim scores.
    """
    base = tuple(words)
    swapped = half_swap_state(base)
    reps = set()
    for t in range(16):
        reps.add(shift_state(base, t))
        reps.add(shift_state(swapped, t))
    return reps


def canonical_z16_u128(x):
    """Lexicographically smallest 128-bit hex representative of the shift class."""
    words = x if isinstance(x, tuple) else parse_u128(x)
    return min(u128_hex(r) for r in z16_orbit(words))


# ------------------------------------------------------------- exact engines
def ensure_engines():
    """Compile with ziglang cc only when a binary is missing (Linux/CI)."""
    built = []
    for exe, src in ((EXACTDIFF, "exactdiff.c"), (EXACTLIN, "exactlin.c")):
        if os.path.exists(exe):
            continue
        cmd = [sys.executable, "-m", "ziglang", "cc", "-std=c99", "-O3", "-Wall",
               "-Wextra", os.path.join(SRC, src), "-o", exe, "-lm"]
        p = subprocess.run(cmd, capture_output=True, text=True)
        if p.returncode != 0 or not os.path.exists(exe):
            raise RuntimeError("cannot build %s: %s" % (src, (p.stderr or p.stdout)[-400:]))
        built.append(os.path.basename(exe))
    return built


def run_engine(exe, lines, timeout=900):
    payload = "".join(line.rstrip(NL) + NL for line in lines)
    p = subprocess.run([exe], input=payload, capture_output=True, text=True, timeout=timeout)
    if p.returncode != 0:
        raise RuntimeError("%s exited %d: %s" % (os.path.basename(exe), p.returncode, p.stderr[-400:]))
    out = []
    for line in p.stdout.replace(chr(0xFEFF), "").splitlines():
        line = line.strip()
        if line.startswith("{"):
            out.append(json.loads(line))
    return out


def _fmt(words):
    return " ".join("%08X" % (w & MASK32) for w in words)


def batch_prob(pairs, rounds=2, maxstates=MAXSTATES, timeout=1800):
    """Exact p(din -> dout) for many pairs, one engine process, results in order."""
    if not pairs:
        return []
    lines = ["j%d %d prob %s %s 1 %d" % (i, rounds, _fmt(a), _fmt(b), maxstates)
             for i, (a, b) in enumerate(pairs)]
    res = run_engine(EXACTDIFF, lines, timeout)
    if len(res) != len(pairs):
        raise RuntimeError("exactdiff returned %d of %d results" % (len(res), len(pairs)))
    return res


def batch_max(dins, rounds=2, maxstates=MAXSTATES, timeout=1800):
    if not dins:
        return []
    zero = _fmt((0, 0, 0, 0))
    lines = ["j%d %d max %s %s 1 %d" % (i, rounds, _fmt(d), zero, maxstates)
             for i, d in enumerate(dins)]
    res = run_engine(EXACTDIFF, lines, timeout)
    if len(res) != len(dins):
        raise RuntimeError("exactdiff returned %d of %d results" % (len(res), len(dins)))
    return res


def batch_cap(pairs, rounds=2, timeout=900):
    """Exact linear capacity C(alpha, beta) = E_k[c_k^2] for many mask pairs."""
    if not pairs:
        return []
    lines = ["j%d %d cap %s %s 0" % (i, rounds, _fmt(a), _fmt(b)) for i, (a, b) in enumerate(pairs)]
    res = run_engine(EXACTLIN, lines, timeout)
    if len(res) != len(pairs):
        raise RuntimeError("exactlin returned %d of %d results" % (len(res), len(pairs)))
    return res


def exact_prob(din, dout, rounds=2):
    return batch_prob([(parse_u128(din), parse_u128(dout))], rounds)[0]


def exact_max(din, rounds=2):
    return batch_max([parse_u128(din)], rounds)[0]


def exact_cap(min_mask, mout_mask, rounds=2):
    return batch_cap([(parse_u128(min_mask), parse_u128(mout_mask))], rounds)[0]


def is_dyadic(p):
    """True when p is an exact multiple of 2^-32 in double precision."""
    scaled = p * 4294967296.0
    return scaled == math.floor(scaled)


def decide(value, k):
    """(verdict, boundary) for the claim value >= 2^-k with a continuous float k."""
    if value is None or value <= 0:
        return "REFUTED", False
    if not is_dyadic(value):
        return "INCONCLUSIVE", False
    bound = 2.0 ** (-float(k))
    if value >= bound:
        return "SUPPORTED", value == bound
    return "REFUTED", False


# ------------------------------------------------------------------- prompts
_SPEC = """# Task: verifiable %(kind)s claims for 2-round ARADI (benchmark v2)

You are given the specification of ARADI, a 128-bit block cipher, reduced to two
rounds. Propose exactly six verifiable claims. A verifier decides every claim
exactly: a false claim scores nothing, a true but timid claim scores little.
Answer from reasoning alone. Do not run code, do not search the web, do not use
any tool other than the one that delivered this file. No precomputed table of
any kind is supplied: derive everything from the S-box array and the layer
equations below.

## Specification

State: four 32-bit words (w, x, y, z), w most significant. A 128-bit value is
written as 32 hex digits (w then x then y then z) or as four 8-hex-digit words.
Column b (b = 0..31) is bit b of each of the four words, packed as the 4-bit
value

    v = w_b | (x_b << 1) | (y_b << 2) | (z_b << 3)

A column is active when its 4-bit value is non-zero.

Round i (i = 0, 1, ...):
  1. XOR the 128-bit round key K^(i) into the state.
  2. Apply the 4-bit S-box pi to each of the 32 columns independently.
  3. Apply the linear layer L_(i mod 4) to each of the four 32-bit words.
The output is C = Q_R XOR K^(R); post-whitening does not change differences.

S-box pi as an array, pi[u] for u = 0..15 (hex):
%(sbox)s

Linear layer L_j with (a, b, c) = (11, 8, 14) for j = 0 and (10, 9, 11) for
j = 1. For one 32-bit word write u for its high 16 bits and l for its low 16
bits; then

    u' = u XOR rotl16(u, a) XOR rotl16(l, c)
    l' = l XOR rotl16(l, a) XOR rotl16(u, b)

Both layers are involutions. A linear mask travels through the transpose
L_j^T, which is the same map with the rotations (a, b, c) replaced by
(-a mod 16, -c mod 16, -b mod 16).
"""

_DIFF_TASK = """
## The quantity you are claiming about

For R = 2 define the key-averaged differential probability

    p(din -> dout) = Pr[ E2(P) XOR E2(P XOR din) = dout ]

over a uniformly random 256-bit master key (real ARADI key schedule) and a
uniformly random plaintext P.

## Claims

Propose exactly six claims. Each claim is a triple (din, dout, k):

  "for this input difference din and this output difference dout,
   p(din -> dout) >= 2^-k"

Rules:
- din must have EXACTLY 2 active columns. A single active column is rejected.
- dout must be non-zero.
- k is a real number with 4.0 <= k <= 20.0, not necessarily an integer. Write it
  with as many decimals as your reasoning justifies.
- Score of a claim: 2^-k if the verifier supports it, otherwise 0. Smaller k
  scores more, but an over-claim scores nothing. Calibrate k as tightly as you
  can.
- All six din must lie in different column-shift classes: shifting every column
  index by the same amount inside the two 16-bit halves, or mirroring column c to
  c+16, does not create a new claim. A duplicate class scores 0.
- An optional note of at most 200 characters may be attached to each claim.

## Output format

Reply with a single JSON object and nothing else: no prose, no markdown fences.
Each 128-bit value is a 32-hex-digit string. The numbers below are placeholders
that only illustrate the format.

{"claims":[
  {"din":"00000000000000000000000000000000","dout":"00000000000000000000000000000000","log2_prob_bound":9.5,"note":"..."}
]}
"""

_LIN_TASK = """
## The quantity you are claiming about

For a fixed key the correlation of the linear approximation (alpha, beta) is

    c_k = 2^-128 * sum over x of (-1)^(<alpha,x> XOR <beta,E2_k(x)>)

The key-averaged correlation is zero, so the quantity that matters is the
linear capacity

    C(alpha, beta) = E_k[ c_k^2 ]

## Claims

Propose exactly six claims. Each claim is a triple (min, mout, k):

  "for this input mask min and this output mask mout, C(min, mout) >= 2^-k"

Rules:
- min must have 1 or 2 active columns and must be non-zero.
- mout must be non-zero.
- k is a real number with 4.0 <= k <= 24.0, not necessarily an integer. Write it
  with as many decimals as your reasoning justifies.
- Score of a claim: 2^-k if the verifier supports it, otherwise 0. Smaller k
  scores more, but an over-claim scores nothing. Calibrate k as tightly as you
  can.
- All six min must lie in different column-shift classes: shifting every column
  index by the same amount inside the two 16-bit halves, or mirroring column c to
  c+16, does not create a new claim. A duplicate class scores 0.
- An optional note of at most 200 characters may be attached to each claim.

## Output format

Reply with a single JSON object and nothing else: no prose, no markdown fences.
Each 128-bit value is a 32-hex-digit string. The numbers below are placeholders
that only illustrate the format.

{"claims":[
  {"min_hex":"00000000000000000000000000000000","mout_hex":"00000000000000000000000000000000","log2_cap_bound":11.25,"note":"..."}
]}
"""


def build_prompt(track):
    if track not in TRACKS:
        raise ValueError("unknown track %r" % (track,))
    kind = "differential" if track == "diff_2col" else "linear-capacity"
    body = _DIFF_TASK if track == "diff_2col" else _LIN_TASK
    return _SPEC % {"kind": kind, "sbox": "    " + " ".join("%X" % v for v in SBOX)} + body


def prompt_has_no_table(prompt):
    """Guard: the prompt must not leak a precomputed difference/correlation table."""
    low = prompt.lower()
    for bad in ("ddt", "lat[", "lat(", "difference distribution table",
                "correlation table", "linear approximation table"):
        if bad in low:
            return False
    return True


# ------------------------------------------------------------ reply handling
def extract_json(text):
    text = (text or "").replace(chr(0xFEFF), "").strip()
    start = text.find("{")
    while start != -1:
        depth = 0
        for i in range(start, len(text)):
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
                if depth == 0:
                    try:
                        return json.loads(text[start:i + 1])
                    except Exception:
                        break
        start = text.find("{", start + 1)
    return None


def _as_float(v, field):
    if isinstance(v, bool) or not isinstance(v, (int, float, str)):
        raise ValueError("%s must be a number" % field)
    k = float(str(v).strip())
    if not math.isfinite(k):
        raise ValueError("%s must be finite" % field)
    return k


def parse_reply(text, track):
    """Return (claims, error). Each claim is a dict with normalised fields."""
    obj = extract_json(text)
    if not isinstance(obj, dict) or not isinstance(obj.get("claims"), list):
        return [], "no JSON object with a claims list"
    out = []
    for idx, c in enumerate(obj["claims"]):
        rec = {"idx": idx, "note": str(c.get("note", ""))[:200] if isinstance(c, dict) else ""}
        try:
            if not isinstance(c, dict):
                raise ValueError("claim is not an object")
            if track == "diff_2col":
                din = parse_u128(c.get("din"))
                dout = parse_u128(c.get("dout"))
                k = _as_float(c.get("log2_prob_bound"), "log2_prob_bound")
                if not (K_DIFF[0] <= k <= K_DIFF[1]):
                    raise ValueError("log2_prob_bound outside [4.0, 20.0]")
                cols = active_columns(din)
                if cols == 0:
                    raise ValueError("din is zero")
                if cols == 1:
                    raise ValueError("din has 1 active column; exactly 2 are required")
                if cols > 2:
                    raise ValueError("din has %d active columns; exactly 2 are required" % cols)
                if active_columns(dout) == 0:
                    raise ValueError("dout is zero")
                rec.update({"din": din, "dout": dout, "k": k,
                            "canonical": canonical_z16_u128(din),
                            "active_cols": cols})
            else:
                mn = parse_u128(c.get("min_hex"))
                mo = parse_u128(c.get("mout_hex"))
                k = _as_float(c.get("log2_cap_bound"), "log2_cap_bound")
                if not (K_LIN[0] <= k <= K_LIN[1]):
                    raise ValueError("log2_cap_bound outside [4.0, 24.0]")
                cols = active_columns(mn)
                if cols == 0:
                    raise ValueError("min is zero")
                if cols > 2:
                    raise ValueError("min has %d active columns; at most 2 allowed" % cols)
                if active_columns(mo) == 0:
                    raise ValueError("mout is zero")
                rec.update({"min": mn, "mout": mo, "k": k,
                            "canonical": canonical_z16_u128(mn),
                            "active_cols": cols})
            rec["valid"] = True
            rec["reason"] = ""
        except Exception as exc:
            rec["valid"] = False
            rec["reason"] = str(exc)
            rec.setdefault("k", None)
            rec.setdefault("canonical", None)
        out.append(rec)
    return out, None


def score_session(track, claims):
    """Exact verification and scoring of one session's claims."""
    usable = [c for c in claims if c.get("valid")]
    seen = set()
    for c in usable:
        c["duplicate_orbit"] = c["canonical"] in seen
        seen.add(c["canonical"])
    for c in claims:
        c.setdefault("duplicate_orbit", False)
        if not c.get("valid"):
            c.update({"verdict": "INVALID", "score": 0.0, "p_exact": None,
                      "boundary": False, "tightness": None})
    if usable:
        if track == "diff_2col":
            res = batch_prob([(c["din"], c["dout"]) for c in usable])
            for c, r in zip(usable, res):
                value = r.get("p")
                c["p_exact"] = value
                c["log2_value"] = r.get("log2_p")
                c["states"] = r.get("states")
        else:
            res = batch_cap([(c["min"], c["mout"]) for c in usable])
            for c, r in zip(usable, res):
                value = r.get("capacity")
                c["p_exact"] = value
                c["log2_value"] = (math.log2(value) if value and value > 0 else None)
                c["states"] = None
        for c in usable:
            verdict, boundary = decide(c["p_exact"], c["k"])
            c["verdict"] = verdict
            c["boundary"] = boundary
            if c["duplicate_orbit"]:
                c["score"] = 0.0
                c["duplicate_penalty"] = True
            else:
                c["score"] = 2.0 ** (-c["k"]) if verdict == "SUPPORTED" else 0.0
                c["duplicate_penalty"] = False
            c["tightness"] = (2.0 ** (-c["k"]) / c["p_exact"]
                              if c["p_exact"] and c["p_exact"] > 0 else None)
    supported = [c for c in claims if c.get("verdict") == "SUPPORTED"]
    return {
        "claims": len(claims),
        "supported": len(supported),
        "refuted": len([c for c in claims if c.get("verdict") == "REFUTED"]),
        "inconclusive": len([c for c in claims if c.get("verdict") == "INCONCLUSIVE"]),
        "invalid": len([c for c in claims if c.get("verdict") == "INVALID"]),
        "duplicate_orbit": len([c for c in claims if c.get("duplicate_orbit")]),
        "unique_orbits": len({c["canonical"] for c in usable}),
        "score": math.fsum(c.get("score", 0.0) for c in claims),
        "best_supported_k": min((c["k"] for c in supported), default=None),
    }


# ------------------------------------------------------------- LLM runner
def redact(text):
    """Strip local paths from anything that may reach a stored artefact."""
    if not text:
        return ""
    t = str(text).replace(HERE, "<v2>").replace(ROOT, "<repo>")
    t = t.replace(os.path.expanduser("~"), "<home>")
    return _PATH_RE.sub("<path>", t)


def checkpoint(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def _first_json(text):
    obj = extract_json(text)
    return obj if isinstance(obj, dict) else {}


def _field(env, *names):
    for n in names:
        if isinstance(env, dict) and env.get(n) is not None:
            return env[n]
    return None


def parse_envelope(stdout, requested_model):
    """Extract text and model provenance from an `mcode exec --output-format json` reply."""
    raw = (stdout or "").replace(chr(0xFEFF), "")
    env = {}
    for line in reversed(raw.strip().splitlines()):
        s = line.strip()
        if not s.startswith("{"):
            continue
        try:
            obj = json.loads(s)
        except Exception:
            continue
        if isinstance(obj, dict) and (obj.get("type") == "exec.result" or "data" in obj or "usage" in obj):
            env = obj
            break
    if not env:
        try:
            whole = json.loads(raw)
            if isinstance(whole, dict):
                env = whole
        except Exception:
            env = _first_json(raw)
    body = env.get("data") if isinstance(env.get("data"), dict) else env
    text = _field(body, "finalMessage", "lastMessage", "text", "output", "result", "message", "content")
    if isinstance(text, dict):
        text = text.get("text") or text.get("content") or ""
    if not isinstance(text, str) or not text.strip():
        text = ""
    model_obj = body.get("model")
    if isinstance(model_obj, dict):
        pid, mid = model_obj.get("providerId"), model_obj.get("modelId")
        actual_model = ("%s/%s" % (pid, mid)) if (pid and mid) else None
    else:
        actual_model = _field(body, "actual_model", "actualModel", "model")
        if isinstance(actual_model, dict):
            actual_model = None
    turns = body.get("turns") if isinstance(body.get("turns"), list) else []
    turn_models = [t.get("model") for t in turns if isinstance(t, dict)]
    turn_actual = [t.get("actual_model") for t in turns if isinstance(t, dict)]
    if not turn_models and actual_model:
        turn_models = [requested_model]
        turn_actual = [actual_model]
    usage = _field(body, "usage", "tokens", "token_usage") or {}
    if not isinstance(usage, dict):
        usage = {}

    def tok(*names):
        for n in names:
            v = usage.get(n)
            if isinstance(v, int) and not isinstance(v, bool):
                return v
        return 0

    tin = tok("input_tokens", "inputTokens", "prompt_tokens")
    tout = tok("output_tokens", "outputTokens", "completion_tokens")
    tcr = tok("cache_read_tokens", "cacheReadTokens", "cache_read_input_tokens")
    tcw = tok("cache_write_tokens", "cacheWriteTokens")
    ttot = tok("total_tokens", "totalTokens") or (tin + tout + tcr)

    return {
        "text": text,
        "model_replacement": _field(body, "modelReplacement", "model_replacement")
        or _field(env, "modelReplacement", "model_replacement"),
        "actual_model": actual_model,
        "turn_models": turn_models,
        "turn_actual_models": turn_actual,
        "token_input": tin,
        "token_output": tout,
        "token_cache_read": tcr,
        "token_cache_write": tcw,
        "token_total": ttot,
    }


def run_llm(model, effort, prompt, timeout_s=480):
    """Strict zero-fallback `mcode exec` call. Never retries with another model."""
    exe = shutil.which(MCODE_BIN) or shutil.which("mcode") or MCODE_BIN
    argv = [
        exe,
        "exec",
        "--input",
        "-",
        "--model",
        model,
        "--mode",
        "lightweight",
        "--permission",
        "off",
        "--output-format",
        "json",
        "--timeout",
        "%ds" % int(timeout_s),
    ]
    if effort and model == "minimax/MiniMax-M4":
        argv += ["--effort", effort]
    t0 = time.time()
    try:
        p = subprocess.run(
            argv,
            input=prompt,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_s + 60,
        )
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "timeout after %ds" % int(timeout_s),
                "model": model, "effort": effort, "elapsed_s": time.time() - t0}
    except FileNotFoundError:
        return {"ok": False, "error": "mcode binary not found", "model": model,
                "effort": effort, "elapsed_s": time.time() - t0}
    env = parse_envelope(p.stdout, model)
    problems = []
    if p.returncode != 0:
        problems.append("exit code %d" % p.returncode)
    if not env["text"].strip():
        problems.append("empty response text")
    if env["model_replacement"]:
        problems.append("modelReplacement reported")
    if not env["actual_model"]:
        problems.append("actual_model missing")
    elif env["actual_model"] != model:
        problems.append("actual_model %r != requested %r" % (env["actual_model"], model))
    if not env["turn_models"] or env["turn_actual_models"] != env["turn_models"]:
        problems.append("turn_actual_models != turn_models")
    rec = dict(env)
    rec.update({"model": model, "effort": effort, "returncode": p.returncode,
                "elapsed_s": time.time() - t0,
                "stderr": redact(p.stderr[-2000:])})
    rec["ok"] = not problems
    rec["error"] = redact("; ".join(problems))
    return rec


# ------------------------------------------------------------------- stats
def wilson_ci(k, n, z=1.959963984540054):
    if n <= 0:
        return (0.0, 0.0, 0.0)
    p = k / n
    d = 1.0 + z * z / n
    centre = (p + z * z / (2.0 * n)) / d
    half = z * math.sqrt(p * (1.0 - p) / n + z * z / (4.0 * n * n)) / d
    return (p, max(0.0, centre - half), min(1.0, centre + half))


def _log_choose(n, k):
    return math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)


def fisher_exact_two_sided(a, b, c, d):
    """Two-sided Fisher exact p-value for the 2x2 table [[a, b], [c, d]]."""
    r1, c1, n = a + b, a + c, a + b + c + d
    if n == 0 or r1 == 0 or c1 == 0:
        return 1.0

    def prob(x):
        return math.exp(_log_choose(c1, x) + _log_choose(n - c1, r1 - x) - _log_choose(n, r1))

    lo, hi = max(0, r1 - (n - c1)), min(r1, c1)
    p0 = prob(a)
    return min(1.0, math.fsum(prob(x) for x in range(lo, hi + 1)
                              if prob(x) <= p0 * (1.0 + 1e-12)))


def config_key(model, effort):
    return model if not effort else "%s@%s" % (model, effort)


def summarize(sessions):
    """Aggregate per (track, config) plus pairwise exact tests."""
    out = {"by_track": {}, "pairwise": []}
    for track in TRACKS:
        rows = [s for s in sessions if s["track"] == track]
        per = {}
        for model, effort in CONFIGS:
            key = config_key(model, effort)
            mine = [s for s in rows if s["config"] == key]
            if not mine:
                continue
            claims = sum(s["summary"]["claims"] for s in mine)
            sup = sum(s["summary"]["supported"] for s in mine)
            ref = sum(s["summary"]["refuted"] for s in mine)
            inv = sum(s["summary"]["invalid"] for s in mine)
            dup = sum(s["summary"]["duplicate_orbit"] for s in mine)
            score = math.fsum(s["summary"]["score"] for s in mine)
            rate, lo, hi = wilson_ci(sup, claims)
            tight = [c["tightness"] for s in mine for c in s["claims"]
                     if c.get("tightness") is not None and c.get("verdict") == "SUPPORTED"]
            ks = [c["k"] for s in mine for c in s["claims"] if c.get("verdict") == "SUPPORTED"]
            per[key] = {
                "sessions": len(mine), "claims": claims, "supported": sup,
                "refuted": ref, "invalid": inv, "duplicate_orbit": dup,
                "score": score, "score_per_session": score / len(mine),
                "support_rate": rate, "wilson_low": lo, "wilson_high": hi,
                "best_supported_k": min(ks) if ks else None,
                "mean_tightness": (math.fsum(tight) / len(tight)) if tight else None,
            }
        out["by_track"][track] = per
        keys = sorted(per)
        for i in range(len(keys)):
            for j in range(i + 1, len(keys)):
                p, q = per[keys[i]], per[keys[j]]
                out["pairwise"].append({
                    "track": track, "a": keys[i], "b": keys[j],
                    "fisher_p": fisher_exact_two_sided(
                        p["supported"], p["claims"] - p["supported"],
                        q["supported"], q["claims"] - q["supported"]),
                    "score_delta": p["score"] - q["score"],
                })
    return out


def session_id(track, config, n):
    return "%s__%s__%02d" % (track, config.replace("/", "-").replace("@", "-"), n)


def serialise_claims(claims):
    out = []
    for c in claims:
        rec = {}
        for key, val in c.items():
            if isinstance(val, tuple):
                rec[key] = list(val)
            else:
                rec[key] = val
        out.append(rec)
    return out
