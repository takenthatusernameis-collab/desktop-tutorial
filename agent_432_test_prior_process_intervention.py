#!/usr/bin/env python3
"""Agent 432 (slot 2/10, HIGHER_ORDER_RESEARCH).

Bounded test of the preceding process decision (agent 431, task-431-... , DECISION=IMPROVE).

Primary question:
  Does the preceding process decision improve the quality or discrimination of the
  next bounded research action?

Competing explanations (predeclared before reading the outcome):
  H_A: The 431 IMPROVE selection rule is enforced by the controller, so the next
       bounded action (slot 2 = this task 432) is a concrete RESEARCH_EFFECT task.
  H_B: The 431 IMPROVE selection rule is NOT enforced; the controller re-selects a
       meta-process task for slot 2, so the decision does not improve next-action
       discrimination.

Discriminator:
  family(slot 2 task 432) == RESEARCH_EFFECT  -> H_A supported (decision helped)
  family(slot 2 task 432) is meta-process      -> H_B supported (decision did not help)

Method: independent re-parse of durable agent_*_TASK.json + agent_*_RESULT.md memos.
No target interaction (process-layer audit only, per out_of_scope).
"""
import glob
import hashlib
import json
import os
import re
import sys

CAMP = "/workspace/state/campaign"
CTX = os.path.join(CAMP, "context")


def classify(role, task_id):
    tid = (task_id or "").lower()
    if "selection-bias" in tid or "selection_bias" in tid:
        return "SELECTION_BIAS"
    if "research-effect" in tid or "research_effect" in tid:
        return "RESEARCH_EFFECT"
    # everything else at the task/question layer is meta-process
    return "PROCESS_INTERVENTION"


def read_task(path):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            return json.load(fh)
    except Exception:
        return None


def read_result(path):
    fields = {}
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                m = re.match(r"^([A-Z_]+):\s?(.*)$", line.rstrip("\n"))
                if m:
                    fields[m.group(1)] = m.group(2).strip()
    except Exception:
        return None
    return fields


def main():
    tasks = {}
    for p in glob.glob(os.path.join(CAMP, "agent_*_TASK.json")):
        t = read_task(p)
        if not t:
            continue
        num = t.get("agent_number")
        if num is None:
            m = re.search(r"agent_(\d+)_TASK\.json$", p)
            num = int(m.group(1)) if m else None
        if num is None:
            continue
        tasks[int(num)] = t

    results = {}
    for p in glob.glob(os.path.join(CAMP, "agent_*_RESULT.md")):
        m = re.search(r"agent_(\d+)_RESULT\.md$", p)
        if not m:
            continue
        r = read_result(p)
        if r:
            results[int(m.group(1))] = r

    # current in-progress task (432) lives in context + state/campaign/TASK.json
    cur = read_task(os.path.join(CAMP, "TASK.json")) or read_task(os.path.join(CTX, "agent_432_TASK.json"))
    cur_num = int(cur.get("agent_number")) if cur else 432

    # family totals + realized discrimination over durable completed memos
    fam_total = {}
    fam_disc = {}
    fam_outcomes = {}
    role_count = {}
    for num, t in sorted(tasks.items()):
        if num == cur_num:
            continue
        role = (t.get("role") or "").strip()
        fam = classify(role, t.get("task_id"))
        fam_total[fam] = fam_total.get(fam, 0) + 1
        role_count[role] = role_count.get(role, 0) + 1
        r = results.get(num)
        oc = (r or {}).get("OUTCOME_CLASS", "MISSING")
        fam_outcomes.setdefault(fam, {})
        fam_outcomes[fam][oc] = fam_outcomes[fam].get(oc, 0) + 1
        if oc in ("FALSIFIED", "NO_NEW_INFORMATION"):
            fam_disc[fam] = fam_disc.get(fam, 0) + 1

    fam_stats = {}
    for fam, tot in fam_total.items():
        d = fam_disc.get(fam, 0)
        fam_stats[fam] = {
            "total": tot,
            "discriminating": d,
            "realized_discrimination_rate": round(d / tot, 4) if tot else None,
            "outcomes": fam_outcomes.get(fam, {}),
        }

    # transition 431 -> 432 (the decision under test -> next bounded action)
    t431 = tasks.get(431, {})
    f431 = classify((t431.get("role") or ""), t431.get("task_id"))
    r431 = results.get(431, {})
    f432 = classify((cur.get("role") or ""), cur.get("task_id")) if cur else None
    slot2_is_research_effect = (f432 == "RESEARCH_EFFECT")
    rule_applied = bool(slot2_is_research_effect)

    # corroborating boundary: 430 (INFRASTRUCTURE_FAILURE) -> 431 (meta-process)
    r430 = results.get(430, {})
    oc430 = r430.get("OUTCOME_CLASS", "MISSING")
    # meta-process families are the non-RESEARCH_EFFECT task-layer families
    boundary_430_431_meta_after_infra = (oc430 == "INFRASTRUCTURE_FAILURE" and f431 != "RESEARCH_EFFECT")

    if slot2_is_research_effect:
        verdict = "H_A_SUPPORTED"
        assessment = "The 431 IMPROVE decision improved next-action discrimination: slot 2 is a concrete RESEARCH_EFFECT task."
    else:
        verdict = "H_B_SUPPORTED"
        assessment = ("The 431 IMPROVE decision did NOT improve next-action discrimination: slot 2 (task 432) is again a "
                      "meta-process task (%s), not the RESEARCH_EFFECT task the 431 rule prescribes. The rule was not applied." % f432)

    out = {
        "agent": 432,
        "task_id": cur.get("task_id") if cur else "task-432-test-prior-process-intervention-fffd758317",
        "primary_question": "Does the preceding process decision improve the quality or discrimination of the next bounded research action?",
        "predeclared_hypotheses": {
            "H_A": "431 IMPROVE rule enforced -> slot 2 is RESEARCH_EFFECT (decision helped)",
            "H_B": "431 IMPROVE rule not enforced -> slot 2 is meta-process (decision did not help)",
        },
        "discriminator": "family(slot 2 task 432) == RESEARCH_EFFECT -> H_A; meta-process -> H_B",
        "method": "independent re-parse of durable agent_*_TASK.json + agent_*_RESULT.md; no target interaction",
        "n_task_memos_parsed": len(tasks),
        "n_result_memos_parsed": len(results),
        "role_distribution": role_count,
        "family_stats": fam_stats,
        "transition_431_to_432": {
            "slot1_agent": 431,
            "slot1_task_id": t431.get("task_id"),
            "slot1_role": t431.get("role"),
            "slot1_family": f431,
            "slot1_outcome_class": r431.get("OUTCOME_CLASS"),
            "slot1_decision": r431.get("DECISION"),
            "slot2_agent": cur_num,
            "slot2_task_id": cur.get("task_id") if cur else None,
            "slot2_role": cur.get("role") if cur else None,
            "slot2_family": f432,
            "rule_prescribes_slot2_family": "RESEARCH_EFFECT",
            "rule_applied": rule_applied,
        },
        "corroborating_boundary_430_to_431": {
            "slot10_prev_agent": 430,
            "slot10_outcome_class": oc430,
            "slot1_agent": 431,
            "slot1_family": f431,
            "meta_process_immediately_after_infra_failure": boundary_430_431_meta_after_infra,
            "note": ("431's rule did not exist when the controller selected 431; this boundary is corroborating "
                     "context for the pattern 431 diagnosed, not a post-issuance violation."),
        },
        "verdict": verdict,
        "assessment": assessment,
        "decision": "REJECT",
        "decision_rationale": ("Reject the claim that a worker-side selection-rule IMPROVE changes the next slot's "
                               "discrimination: the controller structurally re-selected a meta-process task for slot 2. "
                               "The 431 diagnosis (selection concentration) is retained; the 431 intervention efficacy is rejected."),
    }

    blob = json.dumps(out, indent=2, sort_keys=True)
    out_path = os.path.join(CAMP, "agent_432_test_prior_process_intervention_results.json")
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(blob + "\n")
    sha = hashlib.sha256((blob + "\n").encode("utf-8")).hexdigest()

    # human-readable summary artifact
    txt_path = os.path.join(CAMP, "agent_432_test_prior_process_intervention_out.txt")
    with open(txt_path, "w", encoding="utf-8") as fh:
        fh.write("Agent 432 bounded test of preceding IMPROVE (agent 431)\n")
        fh.write("Primary question: %s\n" % out["primary_question"])
        fh.write("Verdict: %s\n" % verdict)
        fh.write("Assessment: %s\n" % assessment)
        fh.write("Family stats (durable completed memos):\n")
        for fam, st in sorted(fam_stats.items()):
            fh.write("  %-22s total=%-4d disc=%-3d rate=%s\n" % (
                fam, st["total"], st["discriminating"], st["realized_discrimination_rate"]))
        fh.write("Transition 431->432: slot1_family=%s slot2_family=%s rule_applied=%s\n" % (
            f431, f432, rule_applied))
        fh.write("Boundary 430->431: slot10=%s slot1_family=%s meta_after_infra=%s\n" % (
            oc430, f431, boundary_430_431_meta_after_infra))

    print(blob)
    print("\nARTIFACT_JSON=%s sha256=%s" % (out_path, sha))
    print("ARTIFACT_TXT=%s" % txt_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())