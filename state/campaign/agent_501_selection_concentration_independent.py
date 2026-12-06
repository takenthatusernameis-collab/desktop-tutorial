#!/usr/bin/env python3
"""Agent 501 independent selection-concentration audit.

Reads durable agent_*_TASK.json + agent_*_RESULT.md memos and computes:
  1. distinct task_id slug distribution (family concentration)
  2. realized discrimination per family (FALSIFIED/NO_NEW_INFORMATION vs
     NEW_EVIDENCE/INFRASTRUCTURE_FAILURE) from the matching RESULT.md
  3. worker-IMPROVE -> next-slot concrete-research propagation
  4. previous_task_id pointer validity at the most recent boundaries
No hidden benchmark/evaluator state is read. Durable memos only.
"""
import glob
import json
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))


def slug_of(task_id):
    if not task_id:
        return "<blank>"
    m = re.match(r"task-\d+-(.+?)-[0-9a-f]{6,}$", task_id)
    if m:
        return m.group(1)
    m = re.match(r"task-\d+-(.+)$", task_id)
    return m.group(1) if m else task_id


def family_of(slug):
    if "selection-bias" in slug or "selection_bias" in slug:
        return "SELECTION_BIAS"
    if "prior-process-intervention" in slug or "process-intervention" in slug:
        return "PROCESS_INTERVENTION"
    if "prior-research-effect" in slug or "research-effect" in slug:
        return "RESEARCH_EFFECT"
    if slug in ("<blank>", "", "controller"):
        return "BLANK"
    return "CONCRETE"


def parse_result(path):
    fields = {}
    try:
        with open(path, "r", errors="replace") as fh:
            for line in fh:
                if ":" in line and line.split(":", 1)[0].isupper():
                    k, v = line.split(":", 1)
                    fields[k.strip()] = v.strip()
    except OSError:
        pass
    return fields


def main():
    task_files = sorted(glob.glob(os.path.join(ROOT, "agent_*_TASK.json")))
    rows = []
    for tf in task_files:
        base = tf[: -len("_TASK.json")]
        rf = base + "_RESULT.md"
        try:
            with open(tf, "r", errors="replace") as fh:
                t = json.load(fh)
        except (OSError, json.JSONDecodeError):
            continue
        num = t.get("agent_number")
        task_id = t.get("task_id", "")
        slug = slug_of(task_id)
        fam = family_of(slug)
        sb = t.get("selection_basis", {}) or {}
        prev_task = t.get("previous_task_id") or sb.get("previous_task_id") or ""
        prev_dec = t.get("previous_decision") or sb.get("previous_decision") or ""
        res = parse_result(rf) if os.path.exists(rf) else {}
        rows.append({
            "num": num,
            "task_id": task_id,
            "slug": slug,
            "fam": fam,
            "prev_task": prev_task,
            "prev_dec": prev_dec,
            "outcome": res.get("OUTCOME_CLASS", "<missing>"),
            "decision": res.get("DECISION", "<missing>"),
        })

    rows.sort(key=lambda r: (r["num"] if r["num"] is not None else 0))

    # 1. family distribution
    fam_count = {}
    slug_count = {}
    for r in rows:
        fam_count[r["fam"]] = fam_count.get(r["fam"], 0) + 1
        slug_count[r["slug"]] = slug_count.get(r["slug"], 0) + 1

    # 2. realized discrimination per family
    disc = {}
    for r in rows:
        d = disc.setdefault(r["fam"], {"FALSIFIED": 0, "NO_NEW_INFORMATION": 0,
                                        "NEW_EVIDENCE": 0, "NEW_HYPOTHESIS": 0,
                                        "INFRASTRUCTURE_FAILURE": 0, "OTHER": 0})
        oc = r["outcome"]
        if oc in d:
            d[oc] += 1
        else:
            d["OTHER"] += 1

    # 3. propagation: worker DECISION=IMPROVE -> next slot fam
    prop = {"improve_total": 0, "improve_next_concrete": 0, "boundaries": []}
    for i in range(len(rows) - 1):
        if rows[i]["decision"] == "IMPROVE":
            prop["improve_total"] += 1
            nxt = rows[i + 1]["fam"]
            if nxt == "CONCRETE":
                prop["improve_next_concrete"] += 1
            prop["boundaries"].append((rows[i]["num"], nxt))

    # 4. pointer validity for last N boundaries
    ptr = []
    for i in range(max(0, len(rows) - 8), len(rows)):
        r = rows[i]
        prev = r["prev_task"]
        valid = "blank"
        if prev:
            m = re.search(r"task-(\d+)-", prev)
            if m:
                pn = int(m.group(1))
                valid = "valid_earlier" if pn < (r["num"] or 0) else "self_or_future"
            else:
                valid = "unparseable"
        ptr.append((r["num"], r["fam"], r["prev_dec"] or "<blank>", valid))

    out = []
    out.append("=== FAMILY DISTRIBUTION (distinct task_id slugs) ===")
    for k, v in sorted(fam_count.items(), key=lambda x: -x[1]):
        out.append(f"  {k:22s} {v}")
    out.append(f"  distinct slugs total: {len(slug_count)}")
    out.append("")
    out.append("=== TOP SLUGS ===")
    for k, v in sorted(slug_count.items(), key=lambda x: -x[1])[:8]:
        out.append(f"  {v:4d}  {k}")
    out.append("")
    out.append("=== REALIZED DISCRIMINATION PER FAMILY ===")
    for fam, d in disc.items():
        realized = d["FALSIFIED"] + d["NO_NEW_INFORMATION"]
        total = sum(d.values())
        rate = (realized / total) if total else 0.0
        out.append(f"  {fam:22s} n={total:4d} realized(FALS+NO_NEW)={realized:3d} "
                   f"rate={rate:.3f}  detail={d}")
    out.append("")
    out.append("=== WORKER IMPROVE -> NEXT-SLOT PROPAGATION ===")
    out.append(f"  IMPROVE decisions: {prop['improve_total']}")
    out.append(f"  next slot CONCRETE: {prop['improve_next_concrete']}")
    rate = (prop["improve_next_concrete"] / prop["improve_total"]) if prop["improve_total"] else 0.0
    out.append(f"  propagation rate: {rate:.4f}")
    out.append("")
    out.append("=== POINTER VALIDITY (last 8 slots) ===")
    for num, fam, pd, valid in ptr:
        out.append(f"  agent {num}: fam={fam:20s} prev_dec={pd:14s} ptr={valid}")

    text = "\n".join(out)
    print(text)
    with open(os.path.join(ROOT, "agent_501_selection_concentration_independent_2026-12-06T2340Z.txt"), "w") as fh:
        fh.write(text + "\n")


if __name__ == "__main__":
    main()