#!/usr/bin/env python3
"""Audit the sub-sessions that produced results/claims/*.json.

For every sample recorded in results/claims/manifest.json this reports the
model and provider exactly as the runtime logged them, the number of messages
per role, and the tool calls that were made (deduplicated by toolCallId, with
a preview of the arguments). The sampling protocol allows exactly one tool
call -- the read of the prompt file -- so this is a compliance check.

Writes results/session_audit.json and prints a table.
  --detail   also print every tool call with its arguments preview
  --probe    also print the distinct "type" strings seen in the logs
  --json     read-only: print the audit as JSON and write no file
"""
import base64
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
RESULTS = os.path.join(ROOT, "results")
SESSIONS = os.environ.get("MCODE_SESSIONS", "")
TOOL_TYPES = {"tool_use", "tool-use", "toolCall", "tool-call", "tool_call"}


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


def walk(node, types, calls, role):
    if isinstance(node, dict):
        t = node.get("type")
        if isinstance(t, str):
            types.add(t)
        name = node.get("name") or node.get("toolName") or node.get("tool_name")
        is_call = (t in TOOL_TYPES) or ("toolName" in node) or ("tool_name" in node)
        if isinstance(name, str) and is_call:
            cid = node.get("toolCallId") or node.get("id")
            key = cid or ("%s#%d" % (name, len(calls)))
            if key not in calls:
                args = node.get("arguments") or node.get("input") or {}
                calls[key] = {"name": name, "role": role,
                              "args": json.dumps(args, ensure_ascii=False)[:400],
                              "child": node.get("child_tool_call_id"),
                              "parent": node.get("parent_tool_call_id")}
        for v in node.values():
            walk(v, types, calls, role)
    elif isinstance(node, list):
        for v in node:
            walk(v, types, calls, role)


def audit(path):
    types, calls, roles = set(), {}, {}
    model = provider = agent = None
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if model is None:
                m = re.search(r'"(model|modelId|model_id)"\s*:\s*"([^"]*)"', line)
                if m:
                    model = m.group(2)
            if provider is None:
                m = re.search(r'"provider"\s*:\s*"([^"]*)"', line)
                if m:
                    provider = m.group(1)
            if agent is None:
                m = re.search(r'"(agentName|requestRef)"\s*:\s*"([^"]*)"', line)
                if m:
                    agent = m.group(2)
            for role in re.findall(r'"role"\s*:\s*"([^"]*)"', line):
                roles[role] = roles.get(role, 0) + 1
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue
            role = obj.get("role") if isinstance(obj, dict) else None
            walk(obj, types, calls, role)
    return {"model": model, "provider": provider, "agent": agent, "roles": roles,
            "tool_calls": list(calls.values()), "tool_call_count": len(calls),
            "types": sorted(types)}


def main():
    detail = "--detail" in sys.argv
    probe = "--probe" in sys.argv
    with open(os.path.join(RESULTS, "claims", "manifest.json"), encoding="utf-8") as fh:
        manifest = json.load(fh)
    out = {}
    for key in sorted(manifest):
        sid = manifest[key].get("session_id")
        path = session_log(sid) if sid else None
        if path is None:
            out[key] = {"session_id": sid, "log": None}
            continue
        info = audit(path)
        info["session_id"] = sid
        info["log"] = path
        out[key] = info
    if "--json" in sys.argv:
        json.dump(out, sys.stdout, indent=1, ensure_ascii=False)
        print()
        return 0
    with open(os.path.join(RESULTS, "session_audit.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
    print("%-12s %-20s %-26s %-5s %s" % ("sample", "model", "provider", "calls", "roles"))
    for key, info in out.items():
        if info.get("log") is None:
            print("%-12s %s" % (key, "log not found"))
            continue
        print("%-12s %-20s %-26s %-5d %s"
              % (key, info["model"], info["provider"], info["tool_call_count"],
                 json.dumps(info["roles"])))
    if detail:
        for key, info in out.items():
            if info.get("log") is None:
                continue
            print("--- %s" % key)
            for c in info["tool_calls"]:
                print("    %-10s role=%s parent=%s child=%s args=%s"
                      % (c["name"], c["role"], c["parent"], c["child"], c["args"]))
    if probe:
        first = next((v for v in out.values() if v.get("log")), None)
        if first:
            print("types:", first["types"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
