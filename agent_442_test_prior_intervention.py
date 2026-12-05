#!/usr/bin/env python3
"""Agent 442 independent test of the preceding process intervention (Agent 441).

Primary question:
  Does the preceding process decision (Agent 441 = IMPROVE) improve the quality
  or discrimination of the NEXT bounded research action (this slot, Agent 442)?

Design (independent of agent_441_selection_concentration.py):
  * Different parsing: read raw text and extract task_id/primary_question with
    line-oriented regex instead of json.load.
  * Different classification: classify by the task_id SUFFIX token (the part
    after the last '-'), which is the stable machine slug, not question text.
  * Decisive live test: inspect the actual controller-selected task for the
    next slot (442) and decide whether it is a CONCRETE target-research task
    (RESEARCH_EFFECT on an unmapped surface) or another META-PROCESS task.
  * Rule simulation: apply Agent 441's own proposed rule to the trailing
    realized discrimination and report what slot 2 SHOULD have been.

This is a process-layer audit only. No target interaction.
"""
import glob
import os
import re
from collections import defaultdict

CAMP = "/workspace/state/campaign"

# Meta-process families (the task/question layer, not concrete target research).
META = {"SELECTION_BIAS", "PROCESS_INTERVENTION", "PROCESS_DECISION",
        "EVAL_PRIOR_RESEARCH"}
# Concrete target-research family.
CONCRETE = "RESEARCH_EFFECT"


def agent_num(path):
    m = re.search(r"agent_(\d+)_", os.path.basename(path))
    return int(m.group(1)) if m else None


def classify_suffix(task_id):
    """Classify by the trailing slug token of task_id (stable machine slug)."""
    t = (task_id or "").strip().lower()
    if not t:
        return "OTHER"
    # take substring after the last '-' that precedes a hex-ish suffix; use the
    # known slug words present anywhere, longest/most-specific first.
    if "selection-bias" in t or "selection_bias" in t:
        return "SELECTION_BIAS"
    if "evaluate-prior-research-effect" in t or "evaluate_prior_research_effect" in t:
        return "EVAL_PRIOR_RESEARCH"
    if "research-effect" in t or "research_effect" in t:
        return "RESEARCH_EFFECT"
    if "process-intervention" in t or "process_intervention" in t:
        return "PROCESS_INTERVENTION"
    if "prior-process" in t or "prior_process" in t:
        return "PROCESS_INTERVENTION"
    if "process-decision" in t or "process_decision" in t:
        return "PROCESS_DECISION"
    return "OTHER"


def read_task_fields(path):
    """Line-oriented raw parse (independent of json.load)."""
    task_id = ""
    question = ""
    role = ""
    try:
        with open(path, "r", errors="replace") as fh:
            for line in fh:
                s = line.strip()
                if s.startswith('"task_id"'):
                    m = re.search(r'"task_id"\s*:\s*"([^"]*)"', s)
                    if m:
                        task_id = m.group(1)
                elif s.startswith('"primary_question"'):
                    m = re.search(r'"primary_question"\s*:\s*"([^"]*)"', s)
                    if m:
                        question = m.group(1)
                elif s.startswith('"role"'):
                    m = re.search(r'"role"\s*:\s*"([^"]*)"', s)
                    if m:
                        role = m.group(1)
    except Exception:
        pass
    return {"task_id": task_id, "question": question, "role": role}


def read_result_fields(path):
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


def main():
    tasks = {}
    for p in glob.glob(os.path.join(CAMP, "agent_*_TASK.json")):
        n = agent_num(p)
        if n is None:
            continue
        tasks[n] = read_task_fields(p)

    results = {}
    for p in glob.glob(os.path.join(CAMP, "agent_*_RESULT.md")):
        n = agent_num(p)
        if n is None:
            continue
        results[n] = read_result_fields(p)

    # ---- independent family distribution ----
    fam_total = defaultdict(int)
    fam_disc = defaultdict(int)  # FALSIFIED + NO_NEW_INFORMATION = realized discrimination
    for n, t in tasks.items():
        fam = classify_suffix(t["task_id"])
        fam_total[fam] += 1
        oc = results.get(n, {}).get("OUTCOME_CLASS", "MISSING")
        if oc in ("FALSIFIED", "NO_NEW_INFORMATION"):
            fam_disc[fam] += 1

    total = len(tasks)
    meta = sum(v for k, v in fam_total.items() if k in META)
    concrete = fam_total.get(CONCRETE, 0)

    # ---- DECISIVE live test: the next bounded action after Agent 441 ----
    prev = 441
    nxt = 442
    prev_dec = results.get(prev, {}).get("DECISION", "MISSING")
    prev_fam = classify_suffix(tasks.get(prev, {}).get("task_id", ""))
    nxt_task = tasks.get(nxt, {})
    nxt_fam = classify_suffix(nxt_task.get("task_id", ""))
    nxt_is_concrete = (nxt_fam == CONCRETE)
    # Did the IMPROVE decision propagate to a concrete research action at nxt?
    propagated = (prev_dec == "IMPROVE") and nxt_is_concrete

    # ---- propagation over all IMPROVE decisions (independent recount) ----
    improve_agents = sorted(n for n, r in results.items()
                            if r.get("DECISION") == "IMPROVE")
    prop_total = 0
    prop_hit = 0
    for n in improve_agents:
        if (n + 1) in tasks:
            prop_total += 1
            if classify_suffix(tasks[n + 1]["task_id"]) == CONCRETE:
                prop_hit += 1

    # ---- rule simulation: Agent 441's proposed gate on trailing discrimination ----
    sb_total = fam_total.get("SELECTION_BIAS", 0)
    sb_disc = fam_disc.get("SELECTION_BIAS", 0)
    rule_retire_sb = (sb_total > 0 and sb_disc == 0)  # retire SELECTION_BIAS
    # What slot 2 should be under the rule: a concrete RESEARCH_EFFECT task.
    rule_expected_slot2 = CONCRETE if rule_retire_sb else "ANY"

    lines = []
    lines.append("AGENT 442 INDEPENDENT TEST OF PRECEDING INTERVENTION (441)")
    lines.append("=" * 64)
    lines.append(f"tasks_parsed={total} results_parsed={len(results)}")
    lines.append("")
    lines.append("INDEPENDENT FAMILY DISTRIBUTION (suffix-slug classifier):")
    lines.append(f"{'family':<22}{'total':>7}{'disc':>7}{'rate':>9}")
    for fam in sorted(fam_total, key=lambda k: -fam_total[k]):
        tot = fam_total[fam]
        d = fam_disc[fam]
        lines.append(f"{fam:<22}{tot:>7}{d:>7}{(d/tot if tot else 0):>9.4f}")
    lines.append("")
    lines.append(f"meta-process tasks = {meta}/{total} "
                 f"({(meta/total if total else 0):.1%}); concrete RESEARCH_EFFECT = {concrete}")
    lines.append("")
    lines.append("DECISIVE LIVE TEST (does 441 IMPROVE improve the NEXT action?):")
    lines.append(f"  prev agent 441: family={prev_fam} decision={prev_dec}")
    lines.append(f"  next agent 442: family={nxt_fam} "
                 f"task_id={nxt_task.get('task_id','?')}")
    lines.append(f"  next action is CONCRETE target research? {nxt_is_concrete}")
    lines.append(f"  IMPROVE propagated to concrete research at next slot? {propagated}")
    lines.append("")
    lines.append("RULE SIMULATION (Agent 441 proposed gate):")
    lines.append(f"  SELECTION_BIAS realized discrimination = {sb_disc}/{sb_total}")
    lines.append(f"  rule says retire SELECTION_BIAS? {rule_retire_sb}")
    lines.append(f"  rule expects slot 2 = {rule_expected_slot2}; actual = {nxt_fam}")
    lines.append(f"  rule applied at slot 2? {nxt_fam == rule_expected_slot2}")
    lines.append("")
    lines.append(f"worker-IMPROVE -> next-slot CONCRETE propagation = {prop_hit}/{prop_total}")
    lines.append("")
    verdict = ("FALSIFIED: preceding IMPROVE did NOT improve next-action discrimination"
               if not propagated else
               "SUPPORTED: preceding IMPROVE propagated to a concrete research action")
    lines.append(f"VERDICT: {verdict}")
    out = "\n".join(lines)
    print(out)
    return out


if __name__ == "__main__":
    main()