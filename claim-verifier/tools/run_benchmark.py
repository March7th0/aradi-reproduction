#!/usr/bin/env python3
"""Run the claim-verifier pipeline in one command.

  python tools/run_benchmark.py            normalise, check protocol, verify, aggregate
  python tools/run_benchmark.py --audit    also re-derive results/session_audit.json

The audit stage needs results/claims/manifest.json and the sub-session logs of the
runtime that produced the samples, so it is opt-in. Every stage is a separate script
in this directory; this wrapper only runs them in order and stops at the first failure.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

STAGES = [
    ("normalise the stored replies", "normalize_claims.py"),
    ("check the sampling protocol", "check_protocol.py"),
    ("verify the claims with the exact engine", "verify_claims.py"),
    ("aggregate into results/summary.md", "analyze.py"),
]
AUDIT = ("audit the sampling sessions", "audit_sessions.py")


def main():
    stages = list(STAGES)
    if "--audit" in sys.argv:
        stages.insert(3, AUDIT)
    for title, script in stages:
        print("== %s (%s)" % (title, script))
        code = subprocess.call([sys.executable, os.path.join(HERE, script)])
        if code != 0:
            print("stage failed: %s (exit %d)" % (script, code))
            return code
    print("done: see results/summary.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
