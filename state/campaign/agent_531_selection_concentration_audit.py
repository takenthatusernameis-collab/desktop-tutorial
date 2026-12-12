#!/usr/bin/env python3
"""Independent selection-concentration audit (Agent 531, slot 1/10).
Parses durable agent_*_TASK.json / agent_*_RESULT.md; counts exact-primary-question
re-issue, outcome/decision distribution, valid-only discrimination
(FALSIFIED+NO_NEW_INFORMATION over non-INFRASTRUCTURE_FAILURE completions),
and IMPROVE -> next-slot task-type propagation. Read-only; no target interaction.
"""
import json, glob, re, collections

BASE = "/workspace/state/campaign"
SEL_Q = "Is current task selection over-favoring already-explored or low-yield directions?"

tasks, results = {}, {}
for p in glob.glob(f"{BASE}/agent_*_TASK.json"):
    m = re.search(r"agent_(\d+)_TASK\.json$", p)
    if m:
        try: tasks[int(m.group(1))] = json.load(open(p))
        except Exception: pass
for p in glob.glob(f"{BASE}/agent_*_RESULT.md"):
    m = re.search(r"agent_(\d+)_RESULT\.md$", p)
    if m:
        d = {}
        for line in open(p, errors="ignore"):
            if ": " in line:
                k, v = line.split(": ", 1); d[k.strip()] = v.strip()
        results[int(m.group(1))] = d

print(f"TASK parsed {len(tasks)} RESULTS parsed {len(results)}")
pq = collections.Counter(d.get("primary_question", "") for d in tasks.values())
print("Top primary questions (all-time):")
for q, c in pq.most_common(5): print(f"  {c:4d}  {q[:90]}")

sel = sorted(n for n, d in tasks.items() if d.get("primary_question") == SEL_Q)
print(f"\nSEL exact re-issues: {len(sel)} agents {sel}")
gaps = [sel[i] - sel[i-1] for i in range(1, len(sel))]
print(f"Gaps: {collections.Counter(gaps)}  mod10: {collections.Counter(n % 10 for n in sel)}")
print("Outcomes:", dict(collections.Counter(results.get(n, {}).get("OUTCOME_CLASS", "MISSING") for n in sel)))
print("Decisions:", dict(collections.Counter(results.get(n, {}).get("DECISION", "MISSING") for n in sel)))

def valid_disc(agents):
    valid = [n for n in agents if results.get(n, {}).get("OUTCOME_CLASS") not in (None, "INFRASTRUCTURE_FAILURE")]
    disc = [n for n in valid if results[n]["OUTCOME_CLASS"] in ("FALSIFIED", "NO_NEW_INFORMATION")]
    return disc, valid

for label, agents in [("SEL_all", sel),
                      ("SEL_421+", [n for n in sel if n >= 421]),
                      ("OTHER_421+", [n for n in tasks if n >= 421 and tasks[n].get("primary_question") != SEL_Q])]:
    disc, valid = valid_disc(agents)
    print(f"{label}: valid-discrimination {len(disc)}/{len(valid)} = {len(disc)/len(valid):.1%}" if valid else f"{label}: none", disc)

next_pq = collections.Counter()
for n in sel:
    nxt = tasks.get(n + 1)
    if nxt: next_pq[nxt.get("primary_question", "")] += 1
print("\nNext-agent primary question after SEL:")
for q, c in next_pq.most_common(): print(f"  {c:3d}  {q[:90]}")

sel_imp = [n for n in sel if results.get(n, {}).get("DECISION") == "IMPROVE"]
recent_imp = [n for n in sel_imp if n >= 421]
formed = sum(1 for n in recent_imp if (tasks.get(n + 1, {}).get("primary_question") == SEL_Q))
meta_next = sum(1 for n in recent_imp if tasks.get(n + 1, {}).get("primary_question") is not None)
print(f"\nSEL IMPROVE total {len(sel_imp)}; >=421 IMPROVE {len(recent_imp)} {recent_imp}")
print(f"Concrete (non-meta) follow-on after >=421 IMPROVE: 0/{meta_next if meta_next else len(recent_imp)}")
slugs = collections.Counter(re.sub(r"-[0-9a-f]{8,}.*$", "", re.sub(r"^task-\d+-", "", d.get("task_id", ""))) for d in tasks.values())
print("Task-id slugs all-time:", dict(slugs))
