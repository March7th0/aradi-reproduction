#!/usr/bin/env python3
"""Check that every sampled session received the same wrapper prompt.

Reads  results/claims/manifest.json   sample -> session id
       prompts/wrapper_prompt.txt     the wrapper instruction that was sent (optional)
Prints a summary; with --json it prints the full per-sample record instead. This
tool never writes a file: save the JSON yourself if you want it under results/.

The first user message of a sub-session also carries runtime-injected
<system-reminder> blocks, which differ between agents and models. This tool strips
those blocks and compares what is left: the wrapper prompt itself.

A few sessions carry one extra user message that is nothing but a runtime
<system-reminder> (the harness asking the model to continue after it hit the output
token limit). Those are reported per sample as `extra_user_messages`, so the claim
"same prompt" stays checkable instead of hidden.
"""
import base64
import glob
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
RESULTS = os.path.join(ROOT, "results")
SESSIONS = os.environ.get("MCODE_SESSIONS", "")
REMINDER = re.compile(r"<system-reminder>.*?</system-reminder>", re.S)


def session_log(session_id):
    if not SESSIONS:
        return None
    b64 = base64.b64encode(session_id.encode()).decode()
    for cand in (b64, b64.rstrip("="), b64.replace("=", "_"), b64.replace("=", "-")):
        hits = glob.glob(os.path.join(SESSIONS, "*", "*", "*", "*session_%s*" % cand,
                                      "messages.jsonl"))
        if hits:
            return hits[0]
    return None


def first_user_text(path):
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue
            if not isinstance(obj, dict):
                continue
            msg = obj.get("message") if isinstance(obj.get("message"), dict) else obj
            if msg.get("role") != "user":
                continue
            content = msg.get("content")
            if isinstance(content, str):
                return content
            if isinstance(content, list):
                return "\n".join(p["text"] for p in content
                                 if isinstance(p, dict) and isinstance(p.get("text"), str))
            return ""
    return None


def user_texts(path):
    """Every user message of a session, in order (same extraction as first_user_text)."""
    out = []
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue
            if not isinstance(obj, dict):
                continue
            msg = obj.get("message") if isinstance(obj.get("message"), dict) else obj
            if msg.get("role") != "user":
                continue
            content = msg.get("content")
            if isinstance(content, str):
                out.append(content)
            elif isinstance(content, list):
                out.append("\n".join(p["text"] for p in content
                                     if isinstance(p, dict) and isinstance(p.get("text"), str)))
            else:
                out.append("")
    return out


def main():
    with open(os.path.join(RESULTS, "claims", "manifest.json"), encoding="utf-8") as fh:
        manifest = json.load(fh)
    expect_path = os.path.join(ROOT, "prompts", "wrapper_prompt.txt")
    expect = None
    if os.path.exists(expect_path):
        with open(expect_path, encoding="utf-8", newline="") as fh:
            expect = fh.read().strip()
    out = {}
    for key in sorted(manifest):
        sid = manifest[key].get("session_id")
        path = session_log(sid) if sid else None
        if path is None:
            out[key] = {"session_id": sid, "log": None}
            continue
        texts = user_texts(path)
        if not texts:
            out[key] = {"session_id": sid, "log": path, "error": "no user message"}
            continue
        text = texts[0]
        stripped = REMINDER.sub("", text).strip()
        extra = []
        for more in texts[1:]:
            more_stripped = REMINDER.sub("", more).strip()
            extra.append({
                "raw_len": len(more),
                "stripped_len": len(more_stripped),
                "sha256_16": hashlib.sha256(more_stripped.encode("utf-8")).hexdigest()[:16],
                "raw_sha256_16": hashlib.sha256(more.encode("utf-8")).hexdigest()[:16],
            })
        out[key] = {
            "session_id": sid,
            "log": path,
            "raw_len": len(text),
            "stripped_len": len(stripped),
            "sha256_16": hashlib.sha256(stripped.encode("utf-8")).hexdigest()[:16],
            "matches_wrapper": (stripped == expect) if expect is not None else None,
            "user_message_count": len(texts),
            "extra_user_messages": extra,
        }
    if "--json" in sys.argv:
        json.dump(out, sys.stdout, indent=1)
        print()
        return 0
    groups = {}
    for key, info in out.items():
        groups.setdefault(info.get("sha256_16", "n/a"), []).append(key)
    print("sessions: %d, distinct stripped prompts: %d" % (len(out), len(groups)))
    for h, keys in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        print("  %s  %d  %s" % (h, len(keys), ", ".join(keys[:6])))
    if expect is not None:
        ok = sum(1 for v in out.values() if v.get("matches_wrapper"))
        print("matches prompts/wrapper_prompt.txt: %d of %d" % (ok, len(out)))
    extra = [k for k, v in out.items() if v.get("user_message_count", 1) > 1]
    if extra:
        blank = sum(1 for k in extra
                    if all(e["stripped_len"] == 0 for e in out[k]["extra_user_messages"]))
        print("sessions with extra user messages: %d (%s)"
              % (len(extra), ", ".join(sorted(extra))))
        print("  of which every extra message is empty after stripping system reminders: %d"
              % blank)
        groups = {}
        for k in extra:
            for e in out[k]["extra_user_messages"]:
                groups.setdefault(e["raw_sha256_16"], []).append(k)
        for h, keys in sorted(groups.items()):
            print("  extra message raw sha %s: %d sample(s) (%s)"
                  % (h, len(keys), ", ".join(sorted(keys))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
