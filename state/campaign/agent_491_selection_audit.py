#!/usr/bin/env python3
import glob, json, os, re

CAMP = "/workspace/state/campaign"

def family_of(task_id, role, pq):
    t = (task_id or "").lower()
    if "task-selection-bias" in t:
        return "SELECTION_BIAS"
    if "test-prior-process-intervention" in t:
        return "PROCESS_INTERVENTION"
    if "evaluate-prior-research-effect" in t:
        return "RESEARCH_EFFECT"
    q = (pq or "").lower()
    if "selection" in q and ("over-favor" in q or "concentration" in q):
        return "SELECTION_BIAS"
    if "preceding process decision" in q or "process intervention" in q:
        return "PROCESS_INTERVENTION"
    if "research-effect" in t or "research effect" in q:
        return "RESEARCH_EFFECT"
    return "CONCRETE"

def parse_result(path):
    d = {}
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                m = re.match(r"^([A-Z_]+):\s?(.*)$", line.rstrip("\n"))
                if m:
                    d.setdefault(m.group(1), m.group(2).strip())
    except Exception:
        pass
    return d

tasks = {}
for tf in sorted(glob.glob(os.path.join(CAMP, "agent_*_TASK.json"))):
    m = re.search(r"agent_(\d+)_TASK\.json$", tf)
    if not m:
        continue
    n = int(m.group(1))
    try:
        with open(tf, encoding="utf-8", errors="replace") as f:
            j = json.load(f)
    except Exception:
        continue
    sb = j.get("selection_basis", {}) or {}
    tasks[n] = {"task_id": j.get("task_id", ""), "role": j.get("role", ""),
                "pq": j.get("primary_question", ""),
                "prev_task_id": sb.get("previous_task_id", ""),
                "prev_decision": sb.get("previous_decision", "")}

results = {}
for rf in glob.glob(os.path.join(CAMP, "agent_*_RESULT.md")):
    m = re.search(r"agent_(\d+)_RESULT\.md$", rf)
    if m:
        results[int(m.group(1))] = parse_result(rf)

fam_counts, fam_disc, fam_infra = {}, {}, {}
for n, t in tasks.items():
    fam = family_of(t["task_id"], t["role"], t["pq"])
    fam_counts[fam] = fam_counts.get(fam, 0) + 1
    oc = results.get(n, {}).get("OUTCOME_CLASS", "").strip()
    if oc in ("FALSIFIED", "NO_NEW_INFORMATION"):
        fam_disc[fam] = fam_disc.get(fam, 0) + 1
    if oc == "INFRASTRUCTURE_FAILURE":
        fam_infra[fam] = fam_infra.get(fam, 0) + 1

improve_total = improve_to_concrete = 0
for n, r in results.items():
    if r.get("DECISION", "").strip() == "IMPROVE":
        improve_total += 1
        nxt = tasks.get(n + 1)
        if nxt and family_of(nxt["task_id"], nxt["role"], nxt["pq"]) == "CONCRETE":
            improve_to_concrete += 1

def mtime(p):
    try:
        return os.stat(p).st_mtime
    except Exception:
        return None

m490, m491 = mtime(os.path.join(CAMP, "agent_490_RESULT.md")), mtime(os.path.join(CAMP, "agent_491_TASK.json"))
boundary = f"{m491 - m490:+.6f} s" if (m490 and m491) else "n/a"

t491 = tasks.get(491, {})
prev_id, prev_dec = t491.get("prev_task_id", ""), t491.get("prev_decision", "")
mm = re.search(r"task-(\d+)-", prev_id or "")
prev_n = int(mm.group(1)) if mm else None

print("=== FRESH INDEPENDENT PARSE (agent_491) ===")
print(f"durable TASK.json parsed: {len(tasks)}  RESULT.md parsed: {len(results)}")
print("family            total   discrim(FALS/NO_NEW)   infra")
for fam in sorted(fam_counts, key=lambda k: -fam_counts[k]):
    tot = fam_counts[fam]; disc = fam_disc.get(fam, 0); pct = 100.0*disc/tot if tot else 0
    print(f"{fam:18} {tot:5}   {disc:5} ({pct:5.1f}%)       {fam_infra.get(fam,0):5}")
print(f"\nworker DECISION=IMPROVE total: {improve_total}")
print(f"worker IMPROVE -> next-slot CONCRETE: {improve_to_concrete}/{improve_total}")
print(f"\nboundary 490->491: {boundary}")
print(f"491 previous_task_id={prev_id!r} -> agent {prev_n}; previous_decision={prev_dec!r}; strictly-earlier-valid={prev_n is not None and prev_n < 491}")
print(f"\nSELECTION_BIAS re-issue count: {fam_counts.get('SELECTION_BIAS',0)}; realized discrimination: {fam_disc.get('SELECTION_BIAS',0)}")
print(f"CONCRETE target-research tasks ever selected: {fam_counts.get('CONCRETE',0)}")