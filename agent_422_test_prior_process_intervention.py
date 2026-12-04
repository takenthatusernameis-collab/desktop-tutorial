#!/usr/bin/env python3
"""Agent 422 (campaign slot 2/10) - HIGHER_ORDER_RESEARCH.

Primary question: Does the preceding process decision (Agent 421, IMPROVE) improve
the quality or discrimination of the next bounded research action?

The preceding decision (task-421) recommended a two-part selection gate:
  (G1) do not re-issue a question family with >=10 trials and 0 FALSIFIED/NO_NEW_INFORMATION
       (e.g. SELECTION_BIAS 0/19);
  (G2) validate previous_task_id is a strictly-earlier same-campaign terminal decision
       (not a blank / frozen self-pointer).

This script independently reproduces the durable evidence and tests whether the gate's
predicted selection-layer effect is observed at the first post-intervention boundary
(slot 1 -> slot 2 of campaign 47346030020:attempt:1).

It is read-only with respect to controller state. It writes one captured-output artifact.
"""
import glob
import json
import os
import re
import sys

CAMPAIGN_DIR = "/workspace/state/campaign"
WORKSPACE = "/workspace"


def parse_memo(path):
    fields = {}
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = re.match(r"^([A-Z_]+):\s?(.*)$", line.rstrip("\n"))
            if m:
                key, val = m.group(1), m.group(2)
                # keep first occurrence (RESULT.md has one of each field)
                if key not in fields:
                    fields[key] = val
    return fields


def agent_num(path):
    m = re.search(r"agent_(\d+)_RESULT\.md$", path)
    return int(m.group(1)) if m else -1


def family_of(task_id, primary_q):
    tid = (task_id or "").lower()
    q = (primary_q or "").lower()
    if "selection-bias" in tid or "task selection over-favoring" in q:
        return "SELECTION_BIAS"
    if "research-effect" in tid or "preceding focused research task" in q or "predicted learning effect" in q:
        return "RESEARCH_EFFECT"
    if "process-intervention" in tid or "preceding process" in q or "process decision" in q:
        return "PROCESS_INTERVENTION"
    if "infrastructure" in tid:
        return "INFRASTRUCTURE"
    return "OTHER"


def load_campaign_map():
    """Map task_id -> campaign_id from every TASK.json."""
    cmap = {}
    for p in glob.glob(os.path.join(CAMPAIGN_DIR, "agent_*_TASK.json")):
        try:
            with open(p, "r", encoding="utf-8", errors="replace") as fh:
                d = json.load(fh)
            tid = d.get("task_id")
            cid = d.get("campaign_id")
            if tid:
                cmap[tid] = cid
        except Exception:
            continue
    return cmap


def main():
    out = []

    def P(*a):
        line = " ".join(str(x) for x in a)
        out.append(line)
        print(line)

    memo_paths = sorted(glob.glob(os.path.join(CAMPAIGN_DIR, "agent_*_RESULT.md")),
                        key=agent_num)
    memos = []
    for p in memo_paths:
        f = parse_memo(p)
        if not f.get("TASK_ID"):
            continue
        f["_agent"] = agent_num(p)
        f["_family"] = family_of(f.get("TASK_ID"), f.get("PRIMARY_QUESTION"))
        memos.append(f)

    cmap = load_campaign_map()

    P("memos parsed: %d" % len(memos))
    P("")

    # ---- per-family outcome + decision distribution ----
    P("=== outcome class by question family (discrimination = FALSIFIED+NO_NEW_INFO share) ===")
    fams = {}
    for m in memos:
        fams.setdefault(m["_family"], []).append(m)
    for fam in sorted(fams):
        rows = fams[fam]
        oc = {}
        dc = {}
        for r in rows:
            oc[r.get("OUTCOME_CLASS", "?")] = oc.get(r.get("OUTCOME_CLASS", "?"), 0) + 1
            dc[r.get("DECISION", "?")] = dc.get(r.get("DECISION", "?"), 0) + 1
        n = len(rows)
        disc = oc.get("FALSIFIED", 0) + oc.get("NO_NEW_INFORMATION", 0)
        P("%-20s n=%-4d discrim_rate=%5.1f%%  outcomes=%s  decisions=%s"
          % (fam, n, 100.0 * disc / n if n else 0.0, oc, dc))
    P("")

    # ---- SELECTION_BIAS growth check ----
    sb = fams.get("SELECTION_BIAS", [])
    sb_agents = sorted(r["_agent"] for r in sb)
    P("=== SELECTION_BIAS family (gate G1 target) ===")
    P("count=%d  agents=%s" % (len(sb), sb_agents))
    P("max_agent=%d" % (max(sb_agents) if sb_agents else -1))
    P("all outcome classes: %s" % {r.get("OUTCOME_CLASS") for r in sb})
    P("decisions: %s" % {r.get("DECISION") for r in sb})
    # did the family grow at slot 2 (agent 422)?
    grew_at_422 = any(r["_agent"] == 422 for r in sb)
    P("SELECTION_BIAS re-issued at agent 422? %s" % grew_at_422)
    P("")

    # ---- previous_task_id validation (gate G2) ----
    P("=== previous_task_id validation (gate G2) ===")
    cur_path = os.path.join(CAMPAIGN_DIR, "agent_422_TASK.json")
    with open(cur_path, "r", encoding="utf-8", errors="replace") as fh:
        cur = json.load(fh)
    prev_tid = cur.get("selection_basis", {}).get("previous_task_id", "")
    prev_dec = cur.get("selection_basis", {}).get("previous_decision", "")
    cur_cid = cur.get("campaign_id")
    P("agent 422 campaign_id      = %s" % cur_cid)
    P("agent 422 previous_task_id = %r" % prev_tid)
    P("agent 422 previous_decision= %r" % prev_dec)

    # locate the memo whose TASK_ID == previous_task_id
    match = [m for m in memos if m.get("TASK_ID") == prev_tid]
    if not match:
        P("G2 RESULT: FAIL - previous_task_id does not resolve to any durable RESULT.md memo")
        g2 = False
    else:
        tgt = match[0]
        tgt_cid = cmap.get(prev_tid)
        strictly_earlier = tgt["_agent"] < 422
        same_campaign = (tgt_cid == cur_cid) and (tgt_cid is not None)
        terminal = bool(tgt.get("DECISION"))
        P("resolved memo: agent=%d task_id=%s" % (tgt["_agent"], prev_tid))
        P("  strictly_earlier( <422 ) = %s" % strictly_earlier)
        P("  same_campaign            = %s (target=%s)" % (same_campaign, tgt_cid))
        P("  terminal(has DECISION)   = %s (%s)" % (terminal, tgt.get("DECISION")))
        g2 = strictly_earlier and same_campaign and terminal
        P("G2 RESULT: %s" % ("PASS" if g2 else "FAIL"))

    # pre-intervention baseline: agent 421 previous_task_id
    p421 = os.path.join(CAMPAIGN_DIR, "agent_421_TASK.json")
    with open(p421, "r", encoding="utf-8", errors="replace") as fh:
        d421 = json.load(fh)
    b421 = d421.get("selection_basis", {})
    P("baseline agent 421 previous_task_id = %r  previous_decision = %r"
      % (b421.get("previous_task_id", ""), b421.get("previous_decision", "")))
    P("")

    # ---- before/after selection-layer comparison ----
    P("=== before/after selection-layer comparison (slot1 agent421 -> slot2 agent422) ===")
    P("dimension                         pre (agent421)            post (agent422)")
    P("previous_task_id                  %-24r %-24r" % (b421.get("previous_task_id", ""), prev_tid))
    P("previous_decision                 %-24r %-24r" % (b421.get("previous_decision", ""), prev_dec))
    P("task family                       %-24s %-24s" % ("SELECTION_BIAS", "HIGHER_ORDER_RESEARCH"))
    P("SELECTION_BIAS count (incl self)  %-24s %-24s" % (len(sb), len(sb)))
    P("")

    # ---- competing-explanation discrimination ----
    P("=== competing-explanation test ===")
    pred_A = g2 and (not grew_at_422)
    P("Explanation A (gate helps): predicts G2 PASS and SELECTION_BIAS not re-issued at slot 2")
    P("  observed: G2=%s  SELECTION_BIAS@422=%s  -> A %s"
      % ("PASS" if g2 else "FAIL", grew_at_422, "SUPPORTED" if pred_A else "not supported"))
    P("Explanation B (no effect / activity): predicts blank/frozen pointer + SELECTION_BIAS re-issued")
    P("  observed: previous_task_id=%r (blank=%s)  -> B %s"
      % (prev_tid, prev_tid == "", "SUPPORTED" if (not g2 and grew_at_422) else "not supported"))
    P("")
    P("DISCRIMINATING: %s" % ("YES - evidence favors A over B" if pred_A else "NO - non-discriminating"))
    return 0 if pred_A else 1


if __name__ == "__main__":
    sys.exit(main())