#!/usr/bin/env python3
"""Strip the runtime envelope from the stored model replies.

results/claims/<arm>_<n>.json starts life as the raw text a sub-agent returned,
which carries the runtime's <task_output ...> envelope and sometimes a sentence
of prose before the JSON object. This tool keeps that raw text as provenance in
results/claims/raw/<arm>_<n>.txt and rewrites results/claims/<arm>_<n>.json as
the extracted JSON object, so every .json file in the repository really is JSON.
"""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
CLAIMS = os.path.join(ROOT, "results", "claims")
RAW = os.path.join(CLAIMS, "raw")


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
                    try:
                        return json.loads(text[start:i + 1])
                    except Exception:
                        break
        start = text.find("{", start + 1)
    return None


def main():
    os.makedirs(RAW, exist_ok=True)
    done = 0
    for path in sorted(glob.glob(os.path.join(CLAIMS, "*.json"))):
        name = os.path.basename(path)
        if name == "manifest.json":
            continue
        with open(path, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        obj = extract_json(text)
        if obj is None:
            print("skip (no JSON object found): %s" % name)
            continue
        raw_path = os.path.join(RAW, os.path.splitext(name)[0] + ".txt")
        if not os.path.exists(raw_path):
            with open(raw_path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(obj, fh, indent=1, ensure_ascii=False)
            fh.write("\n")
        done += 1
    print("normalised %d claim files" % done)
    return 0


if __name__ == "__main__":
    sys.exit(main())
