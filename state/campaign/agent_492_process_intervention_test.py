#!/usr/bin/env python3
"""Agent 492 (slot 2/10) higher-order research.

Primary question: Does the preceding process decision (agent 491, IMPROVE)
improve the quality or discrimination of the next bounded research action
(the task the controller assigned to slot 2 = agent 492)?

Method: independent durable-record comparison / reproduction.
  H1 (decision helps): 491's IMPROVE is consumed -> slot 2 is a CONCRETE
      falsifiable target experiment on a non-EXHAUSTED surface.
  H0 (no propagation): slot 2 is another meta-process audit in the same
      family 491 said to retire.

We classify every durable task by task_id slug, compute realized
discrimination (FALSIFIED rate) per family, compute worker-IMPROVE ->
next-slot-CONCRETE propagation, and resolve the 491->492 boundary
(mtime delta + previous_task_id validity + next-slot family).
"""
import json, glob, re, os, collections, hashlib

D = os.path.dirname(os.path.abspath(__file__))

def slug_of(tid: str) -> str:
    m = re.match(r'task-\d+-(.*)', tid or '')
    s = m.group(1) if m else (tid or '')
    return re.sub(r'-[0-9a-f]{8,}$', '', s)

# ---- load tasks ----
tasks = {}   # agent_num -> dict
for f in glob.glob(os.path.join(D, 'agent_*_TASK.json')):
    try:
        d = json.load(open(f))
    except Exception:
        continue
    m = re.search(r'agent_(\d+)_TASK\.json$', f)
    if not m:
        continue
    n = int(m.group(1))
    d['_agent'] = n
    d['_slug'] = slug_of(d.get('task_id', ''))
    tasks[n] = d

# ---- load results ----
results = {}  # agent_num -> dict
for f in glob.glob(os.path.join(D, 'agent_*_RESULT.md')):
    m = re.search(r'agent_(\d+)_RESULT\.md$', f)
    if not m:
        continue
    n = int(m.group(1))
    txt = open(f, encoding='utf-8', errors='replace').read()
    fields = {}
    for line in txt.splitlines():
        mm = re.match(r'^([A-Z_]+):\s?(.*)$', line)
        if mm:
            fields[mm.group(1)] = mm.group(2).strip()
    fields['_agent'] = n
    fields['_file'] = f
    results[n] = fields

# ---- family classification ----
# CONCRETE = any task whose slug is NOT one of the 3 known meta slugs.
META = {'test-prior-process-intervention',
        'evaluate-prior-research-effect',
        'task-selection-bias'}
def family(n):
    s = tasks.get(n, {}).get('_slug', '')
    return 'CONCRETE' if s not in META else s

# ---- family realized discrimination (FALSIFIED / trials with a result) ----
fam_trials = collections.Counter()
fam_falsified = collections.Counter()
fam_decisions = collections.Counter()
for n, r in results.items():
    if n not in tasks:
        continue
    fam = family(n)
    dec = r.get('DECISION', '')
    oc = r.get('OUTCOME_CLASS', '')
    fam_trials[fam] += 1
    fam_decisions[(fam, dec)] += 1
    if oc == 'FALSIFIED' or dec == 'REJECT':
        fam_falsified[fam] += 1

# ---- worker-IMPROVE -> next-slot CONCRETE propagation ----
improve_agents = [n for n, r in results.items() if r.get('DECISION') == 'IMPROVE']
prop_total = 0
prop_concrete = 0
for n in improve_agents:
    nxt = n + 1
    if nxt in tasks:
        prop_total += 1
        if family(nxt) == 'CONCRETE':
            prop_concrete += 1

# ---- 491 -> 492 boundary resolution ----
def mtime(p):
    try:
        return os.stat(p).st_mtime_ns
    except Exception:
        return None
b491 = mtime(os.path.join(D, 'agent_491_RESULT.md'))
b492 = mtime(os.path.join(D, 'agent_492_TASK.json'))
delta_s = (b492 - b491) / 1e9 if (b491 and b492) else None

t492 = tasks.get(492, {})
prev_id = t492.get('selection_basis', {}).get('previous_task_id', '')
prev_dec = t492.get('selection_basis', {}).get('previous_decision', '')
# validate previous_task_id strictly-earlier, same campaign, terminal
prev_valid = None
if prev_id:
    mprev = re.match(r'task-(\d+)-', prev_id)
    if mprev:
        pn = int(mprev.group(1))
        prev_valid = (pn < 492) and (pn in results)
prev_family_492 = family(492)

# ---- hashes of key inputs for reproducibility ----
def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest() if os.path.exists(p) else None

summary = {
    'total_tasks': len(tasks),
    'total_results': len(results),
    'family_trials': dict(fam_trials),
    'family_falsified_or_reject': dict(fam_falsified),
    'family_realized_discrimination': {
        k: round(fam_falsified[k] / fam_trials[k], 4) for k in fam_trials
    },
    'worker_improve_count': len(improve_agents),
    'improve_to_concrete_propagation': f'{prop_concrete}/{prop_total}',
    'boundary_491_to_492': {
        'result_491_mtime_ns': b491,
        'task_492_mtime_ns': b492,
        'delta_seconds': round(delta_s, 6) if delta_s is not None else None,
        'just_in_time': (delta_s is not None and 0 <= delta_s < 5),
        'task_492_id': t492.get('task_id'),
        'task_492_family': prev_family_492,
        'previous_task_id': prev_id,
        'previous_decision': prev_dec,
        'previous_task_id_valid_strictly_earlier': prev_valid,
    },
    'sha256': {
        'agent_491_RESULT.md': sha(os.path.join(D, 'agent_491_RESULT.md')),
        'agent_492_TASK.json': sha(os.path.join(D, 'agent_492_TASK.json')),
    },
    'h1_decision_consumed_next_slot_concrete': (prev_family_492 == 'CONCRETE'),
}
print(json.dumps(summary, indent=2))
json.dump(summary, open(os.path.join(D, 'agent_492_process_intervention_test_results.json'), 'w'), indent=2)