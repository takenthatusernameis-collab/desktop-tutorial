#!/usr/bin/env python3
"""Agent 421 independent artifact: task/question-layer selection-concentration comparison.

Reads durable RESULT.md memos (worker-visible campaign state) and quantifies:
  1. question-family concentration across all memos;
  2. realized discrimination rate (FALSIFIED + NO_NEW_INFORMATION share) per family;
  3. recent per-block outcome mix.

Read-only. No target interaction. No controller-owned state mutated.
"""
import glob
import os
import re
from collections import Counter, defaultdict

HERE = "/workspace/state/campaign"


def num(path):
    m = re.search(r"agent_(\d+)_RESULT\.md$", path)
    return int(m.group(1)) if m else -1


def field(txt, name):
    m = re.search(rf"^{name}:\s*(.*)$", txt, re.M)
    return m.group(1).strip() if m else ""


def qkey(q):
    q = q.lower()
    if "over-favoring" in q:
        return "SELECTION_BIAS"
    if "preceding process decision" in q:
        return "PROCESS_DECISION"
    if "preceding focused research task" in q or "predicted learning effect" in q:
        return "RESEARCH_EFFECT"
    if "controller could not validate" in q or not q:
        return "INVALID"
    return "OTHER"


def main():
    files = sorted(
        (f for f in glob.glob(os.path.join(HERE, "agent_*_RESULT.md")) if num(f) >= 0),
        key=num,
    )
    fam = defaultdict(Counter)
    blocks = defaultdict(Counter)
    for f in files:
        n = num(f)
        txt = open(f, encoding="utf-8", errors="replace").read()
        k = qkey(field(txt, "PRIMARY_QUESTION"))
        fam[k][field(txt, "OUTCOME_CLASS")] += 1
        blocks[(n - 1) // 10][field(txt, "OUTCOME_CLASS")] += 1

    print(f"memos parsed: {len(files)}")
    print("\n=== outcome by question family (discrimination = FALSIFIED+NO_NEW_INFO share) ===")
    for k, c in sorted(fam.items(), key=lambda x: -sum(x[1].values())):
        tot = sum(c.values())
        disc = (c.get("FALSIFIED", 0) + c.get("NO_NEW_INFORMATION", 0)) / tot * 100 if tot else 0
        print(f"{k:<16} n={tot:<4} discrim_rate={disc:5.1f}%  {dict(c)}")

    print("\n=== recent per-block outcomes (blocks 31-42) ===")
    for b in sorted(blocks):
        if b < 31:
            continue
        print(f"block {b*10+1:>3}-{b*10+10:<3} {dict(blocks[b])}")


if __name__ == "__main__":
    main()