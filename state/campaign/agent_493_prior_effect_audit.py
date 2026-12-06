#!/usr/bin/env python3
"""Agent 493 bounded prior-effect audit (read-only).

Primary question: Did the preceding focused research task (agent 492, DECISION=REJECT)
produce the predicted learning effect, or did it only create activity?

Discriminating comparison (no reliance on agent confidence):
  H1 (learning): 492's REJECT was consumed -> next slot (493) is a CONCRETE target
      experiment / materially different family, and worker DECISIONs propagate.
  H0 (activity): 492's REJECT was NOT consumed -> next slot (493) is another
      meta-audit in the same converged family; worker->concrete propagation stays 0/N.

Observables computed independently from durable files:
  (a) family classification of every durable TASK.json (meta slugs vs CONCRETE)
  (b) full-history worker-IMPROVE/REJECT -> next-slot-CONCRETE propagation
  (c) 492->493 boundary timing (just-in-time delta)
  (d) pointer validity in agent_493_TASK.json (consumed pointer vs consumed substance)
  (e) disk-existence of 492's 3 claimed artifacts
"""
import json, os, glob, hashlib, re

CAMP = "/workspace/state/campaign"
META_SLUGS = ("test-prior-process-intervention", "evaluate-prior-research-effect", "task-selection-bias")

def slug_family(task_id):
    if not task_id:
        return "UNKNOWN"
    for s in META_SLUGS:
        if s in task_id:
            return {"test-prior-process-intervention": "PROCESS_INTERVENTION",
                    "evaluate-prior-research-effect": "RESEARCH_EFFECT",
                    "task-selection-bias": "SELECTION_BIAS"}[s]
    return "CONCRETE"

def load_json(p):
    try:
        with open(p) as f:
            return json.load(f)
    except Exception:
        return None

# ---- (a) classify all durable TASK.json by family ----
tasks = {}
for p in glob.glob(os.path.join(CAMP, "agent_*_TASK.json")):
    m = re.search(r"agent_(\d+)_TASK\.json$", p)
    if not m:
        continue
    n = int(m.group(1))
    d = load_json(p)
    if d is None:
        continue
    tasks[n] = {"task_id": d.get("task_id"), "family": slug_family(d.get("task_id")),
                "prev": (d.get("selection_basis") or {}).get("previous_task_id"),
                "prev_dec": (d.get("selection_basis") or {}).get("previous_decision")}

fam_counts = {}
for n, t in tasks.items():
    fam_counts[t["family"]] = fam_counts.get(t["family"], 0) + 1
concrete = sorted(n for n, t in tasks.items() if t["family"] == "CONCRETE")

# ---- (b) parse all RESULT.md DECISION + OUTCOME_CLASS ----
results = {}
for p in glob.glob(os.path.join(CAMP, "agent_*_RESULT.md")):
    m = re.search(r"agent_(\d+)_RESULT\.md$", p)
    if not m:
        continue
    n = int(m.group(1))
    dec = oc = None
    try:
        with open(p, errors="replace") as f:
            for line in f:
                if line.startswith("DECISION:"):
                    dec = line.split(":", 1)[1].strip()
                elif line.startswith("OUTCOME_CLASS:"):
                    oc = line.split(":", 1)[1].strip()
    except Exception:
        pass
    results[n] = {"decision": dec, "outcome": oc}

# propagation: worker DECISION in {IMPROVE,REJECT} at slot i -> slot i+1 CONCRETE
prop = {"IMPROVE": [0, 0], "REJECT": [0, 0]}  # [propagated, total]
for n, r in results.items():
    d = r["decision"]
    if d in prop and (n + 1) in tasks:
        prop[d][1] += 1
        if tasks[n + 1]["family"] == "CONCRETE":
            prop[d][0] += 1

# ---- (c) 492->493 just-in-time boundary ----
def mt(p):
    try:
        return os.stat(p).st_mtime_ns
    except Exception:
        return None
b_res, b_task = mt(os.path.join(CAMP, "agent_492_RESULT.md")), mt(os.path.join(CAMP, "agent_493_TASK.json"))
delta_ms = (b_task - b_res) / 1e6 if (b_res and b_task) else None

# ---- (d) pointer validity for 493 ----
t493 = tasks.get(493, {})
prev_id = t493.get("prev")
prev_n = None
if prev_id:
    mm = re.search(r"task-(\d+)-", prev_id)
    if mm:
        prev_n = int(mm.group(1))
pointer_valid = (prev_n is not None and prev_n < 493 and prev_id in {v["task_id"] for v in tasks.values()})

# ---- (e) 492 artifact disk-existence ----
art = {}
for f in ["agent_492_process_intervention_test.py",
          "agent_492_process_intervention_test_out.txt",
          "agent_492_process_intervention_test_results.json"]:
    p = os.path.join(CAMP, f)
    if os.path.isfile(p) and os.path.getsize(p) > 0:
        h = hashlib.sha256(open(p, "rb").read()).hexdigest()
        art[f] = {"exists": True, "size": os.path.getsize(p), "sha256": h}
    else:
        art[f] = {"exists": False}

# ---- consecutive meta slots ending at 493 ----
consec = 0
k = 493
while k in tasks and tasks[k]["family"] != "CONCRETE":
    consec += 1
    k -= 1

out = {
    "agent": 493,
    "task_family_493": t493.get("family"),
    "task_id_493": t493.get("task_id"),
    "family_counts": fam_counts,
    "concrete_task_count": len(concrete),
    "concrete_task_agents": concrete,
    "propagation": prop,
    "boundary_492_to_493_ms": delta_ms,
    "pointer_493": {"previous_task_id": prev_id, "previous_decision": t493.get("prev_dec"),
                    "resolved_prev_agent": prev_n, "valid": pointer_valid},
    "agent_492_artifacts": art,
    "consecutive_meta_slots_ending_at_493": consec,
    "H1_learning_supported": (t493.get("family") == "CONCRETE" and len(concrete) > 0
                              and (prop["IMPROVE"][0] + prop["REJECT"][0]) > 0),
    "H0_activity_supported": (t493.get("family") != "CONCRETE"
                              and len(concrete) == 0
                              and prop["IMPROVE"][0] == 0 and prop["REJECT"][0] == 0),
}

print(json.dumps(out, indent=2))
with open(os.path.join(CAMP, "agent_493_prior_effect_audit_results.json"), "w") as f:
    json.dump(out, f, indent=2)
print("\nWROTE agent_493_prior_effect_audit_results.json")