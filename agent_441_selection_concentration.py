#!/usr/bin/env python3
"""Agent 441 independent selection-concentration comparison.

Fresh parse (not inherited) of durable TASK.json + RESULT.md memos to test:
  Q: Is task/question-layer selection over-favoring already-explored / low-yield dirs?
Outputs per-family realized-discrimination, meta-process share, SELECTION_BIAS
re-issue count, and worker-IMPROVE -> next-slot propagation.
"""
import glob
import json
import os
import re
from collections import defaultdict

CAMP = "/workspace/state/campaign"
TASK_GLOB = os.path.join(CAMP, "agent_*_TASK.json")
RES_GLOB = os.path.join(CAMP, "agent_*_RESULT.md")


def classify(task_id, question):
    t = (task_id or "").lower()
    q = (question or "").lower()
    if "selection-bias" in t or "selection_bias" in t:
        return "SELECTION_BIAS"
    # meta-audit of a prior research task's effect (NOT concrete target research)
    if "evaluate-prior-research-effect" in t or "evaluate_prior_research_effect" in t:
        return "EVAL_PRIOR_RESEARCH"
    if "research-effect" in t or "research_effect" in t:
        return "RESEARCH_EFFECT"
    if "process-intervention" in t or "process_intervention" in t:
        return "PROCESS_INTERVENTION"
    if "process-decision" in t or "process_decision" in t:
        return "PROCESS_DECISION"
    if "prior-process" in t or "prior_process" in t:
        return "PROCESS_INTERVENTION"
    # fall back to question text
    if "task selection" in q and "over-favoring" in q:
        return "SELECTION_BIAS"
    if "learning effect" in q or "research task produce" in q:
        return "EVAL_PRIOR_RESEARCH"
    return "OTHER"


def parse_result(path):
    fields = {}
    try:
        with open(path, "r", errors="replace") as fh:
            for line in fh:
                m = re.match(r"^([A-Z_]+):\s?(.*)$", line.rstrip("\n"))
                if m:
                    fields[m.group(1)] = m.group(2).strip()
    except Exception:
        pass
    return fields


def agent_num(path):
    m = re.search(r"agent_(\d+)_", os.path.basename(path))
    return int(m.group(1)) if m else None


def main():
    tasks = {}
    for p in glob.glob(TASK_GLOB):
        try:
            with open(p) as fh:
                d = json.load(fh)
        except Exception:
            continue
        n = agent_num(p)
        if n is None:
            continue
        tasks[n] = {
            "task_id": d.get("task_id", ""),
            "question": d.get("primary_question", ""),
            "role": d.get("role", ""),
        }

    results = {}
    for p in glob.glob(RES_GLOB):
        n = agent_num(p)
        if n is None:
            continue
        results[n] = parse_result(p)

    # family stats
    fam_total = defaultdict(int)
    fam_disc = defaultdict(int)  # FALSIFIED + NO_NEW_INFORMATION
    fam_outcome = defaultdict(lambda: defaultdict(int))
    for n, t in tasks.items():
        fam = classify(t["task_id"], t["question"])
        fam_total[fam] += 1
        r = results.get(n, {})
        oc = r.get("OUTCOME_CLASS", "MISSING")
        dec = r.get("DECISION", "MISSING")
        fam_outcome[fam][oc] += 1
        if oc in ("FALSIFIED", "NO_NEW_INFORMATION"):
            fam_disc[fam] += 1

    total_tasks = len(tasks)
    meta = sum(v for k, v in fam_total.items()
               if k in ("SELECTION_BIAS", "PROCESS_INTERVENTION", "PROCESS_DECISION",
                        "EVAL_PRIOR_RESEARCH"))
    # SELECTION_BIAS re-issue list
    sb_agents = sorted(n for n, t in tasks.items()
                       if classify(t["task_id"], t["question"]) == "SELECTION_BIAS")

    # worker-IMPROVE -> next-slot RESEARCH_EFFECT propagation
    improve_agents = sorted(n for n, r in results.items()
                            if r.get("DECISION") == "IMPROVE")
    prop_total = 0
    prop_hit = 0
    for n in improve_agents:
        nxt = n + 1
        if nxt in tasks:
            prop_total += 1
            nf = classify(tasks[nxt]["task_id"], tasks[nxt]["question"])
            if nf == "RESEARCH_EFFECT":
                prop_hit += 1

    # current block (441-450) composition
    block = {n: tasks[n] for n in range(441, 451) if n in tasks}

    lines = []
    lines.append("AGENT 441 SELECTION-CONCENTRATION COMPARISON")
    lines.append("=" * 60)
    lines.append(f"tasks_parsed={total_tasks} results_parsed={len(results)}")
    lines.append("")
    lines.append("PER-FAMILY (task/question layer):")
    lines.append(f"{'family':<22}{'total':>7}{'disc':>7}{'rate':>9}")
    for fam in sorted(fam_total, key=lambda k: -fam_total[k]):
        tot = fam_total[fam]
        d = fam_disc[fam]
        rate = (d / tot) if tot else 0.0
        lines.append(f"{fam:<22}{tot:>7}{d:>7}{rate:>9.4f}")
    lines.append("")
    lines.append(f"meta-process tasks = {meta}/{total_tasks} = "
                 f"{(meta/total_tasks if total_tasks else 0):.1%}")
    lines.append("")
    lines.append(f"SELECTION_BIAS re-issue count = {len(sb_agents)}")
    lines.append(f"SELECTION_BIAS agents = {sb_agents}")
    sb_disc = fam_disc.get("SELECTION_BIAS", 0)
    sb_tot = fam_total.get("SELECTION_BIAS", 0)
    lines.append(f"SELECTION_BIAS realized discrimination = {sb_disc}/{sb_tot}")
    lines.append("")
    lines.append("OUTCOME CLASS by family:")
    for fam in sorted(fam_outcome):
        parts = ", ".join(f"{k}={v}" for k, v in sorted(fam_outcome[fam].items()))
        lines.append(f"  {fam}: {parts}")
    lines.append("")
    lines.append(f"worker-IMPROVE -> next-slot RESEARCH_EFFECT propagation = "
                 f"{prop_hit}/{prop_total}")
    lines.append("")
    lines.append("CURRENT BLOCK 441-450 composition:")
    for n in sorted(block):
        t = block[n]
        fam = classify(t["task_id"], t["question"])
        r = results.get(n, {})
        lines.append(f"  agent {n}: {fam:<20} role={t['role']:<20} "
                     f"decision={r.get('DECISION','?')} outcome={r.get('OUTCOME_CLASS','?')}")
    out = "\n".join(lines)
    print(out)
    return out


if __name__ == "__main__":
    main()