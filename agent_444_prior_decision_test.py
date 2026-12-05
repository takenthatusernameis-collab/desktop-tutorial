#!/usr/bin/env python3
"""Agent 444 independent reproduction.

Primary question: Does the preceding process decision (Agent 443 REJECT)
improve the quality or discrimination of the next bounded research action
(this slot, Agent 444)?

Method (independent of 442/443 implementations):
- Enumerate every agent_*_TASK.json across the durable archive + current block.
- Dedupe by task_id.
- Classify each task_id slug into META-PROCESS vs CONCRETE-RESEARCH using an
  explicit allowlist of the three known meta slugs, so any concrete
  RESEARCH_EFFECT task would be surfaced as "CONCRETE" (i.e. not in the meta set).
- Report the realized discrimination of the SELECTION_BIAS family
  (FALSIFIED / NO_NEW_INFORMATION outcomes) from RESULT.md files.
- Report the propagation statistic: worker DECISION in {IMPROVE,REJECT} ->
  next-slot task is CONCRETE research.
- Emit the mtime discriminator for the 443->444 boundary.
"""
import glob, json, re, os, collections, datetime

META_SLUGS = {
    "test-prior-process-intervention",
    "evaluate-prior-research-effect",
    "task-selection-bias",
}

def slug_of(tid):
    m = re.match(r"task-\d+-(.*)-[0-9a-f]{6,}$", tid or "")
    return m.group(1) if m else (tid or "<none>")

def load_tasks():
    files = set(glob.glob("state/campaign/agent_*_TASK.json")) | set(
        glob.glob("state/campaign/context/agent_*_TASK.json")
    )
    by_id = {}
    for f in files:
        try:
            d = json.load(open(f))
        except Exception:
            continue
        tid = d.get("task_id")
        if not tid:
            continue
        by_id[tid] = d
    return by_id

def load_results():
    files = set(glob.glob("state/campaign/agent_*_RESULT.md")) | set(
        glob.glob("state/campaign/context/agent_*_RESULT.md")
    )
    out = {}
    for f in files:
        try:
            txt = open(f, encoding="utf-8", errors="replace").read()
        except Exception:
            continue
        fields = {}
        for line in txt.splitlines():
            m = re.match(r"^([A-Z_]+):\s?(.*)$", line)
            if m:
                fields[m.group(1)] = m.group(2).strip()
        # key by task_id if present else filename
        key = fields.get("TASK_ID") or os.path.basename(f)
        out[key] = fields
    return out

def main():
    tasks = load_tasks()
    results = load_results()

    slugs = collections.Counter()
    concrete = []
    for tid, d in tasks.items():
        s = slug_of(tid)
        slugs[s] += 1
        if s not in META_SLUGS:
            concrete.append((tid, s, d.get("role")))

    print("=== TASK LAYER (deduped by task_id) ===")
    print("distinct task_ids:", len(tasks))
    for k, v in slugs.most_common():
        tag = "META" if k in META_SLUGS else "CONCRETE-RESEARCH"
        print("  %-40s %4d  [%s]" % (k, v, tag))
    print("CONCRETE research tasks found:", len(concrete))
    for c in concrete[:20]:
        print("   CONCRETE:", c)

    # SELECTION_BIAS realized discrimination
    sb = [r for r in results.values() if "task-selection-bias" in (r.get("TASK_ID") or "")]
    disc = sum(1 for r in sb if r.get("OUTCOME_CLASS") in ("FALSIFIED", "NO_NEW_INFORMATION"))
    print("\n=== SELECTION_BIAS realized discrimination ===")
    print("selection-bias results:", len(sb), " FALSIFIED/NO_NEW_INFORMATION:", disc)

    # propagation: worker DECISION -> next slot concrete
    # build numeric agent index from task_id
    def agentnum(tid):
        m = re.match(r"task-(\d+)-", tid or "")
        return int(m.group(1)) if m else None
    idx = {}
    for tid, d in tasks.items():
        n = agentnum(tid)
        if n is not None:
            idx[n] = d
    prop_total = 0
    prop_concrete = 0
    for n, d in idx.items():
        prev = d.get("selection_basis", {}).get("previous_task_id")
        if not prev:
            continue
        pn = agentnum(prev)
        if pn is None:
            continue
        pr = results.get(prev)
        if not pr:
            continue
        dec = pr.get("DECISION")
        if dec in ("IMPROVE", "REJECT"):
            prop_total += 1
            s = slug_of(d.get("task_id"))
            if s not in META_SLUGS:
                prop_concrete += 1
    print("\n=== PROPAGATION worker DECISION(IMPROVE/REJECT) -> next-slot CONCRETE ===")
    print("%d/%d" % (prop_concrete, prop_total))

    # mtime discriminator 443 -> 444
    print("\n=== MTIME DISCRIMINATOR 443 -> 444 ===")
    def mt(p):
        return os.stat(p).st_mtime
    r443 = "state/campaign/context/agent_443_RESULT.md"
    t444 = "state/campaign/context/agent_444_TASK.json"
    if os.path.exists(r443) and os.path.exists(t444):
        dr = mt(r443); dt = mt(t444)
        print("443_RESULT mtime:", datetime.datetime.fromtimestamp(dr, datetime.timezone.utc).isoformat())
        print("444_TASK  mtime:", datetime.datetime.fromtimestamp(dt, datetime.timezone.utc).isoformat())
        print("delta seconds: %+.6f" % (dt - dr))
        print("444 task created AFTER 443 REJECT existed:", dt > dr)
    print("\nDONE")

if __name__ == "__main__":
    main()