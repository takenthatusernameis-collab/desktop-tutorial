#!/usr/bin/env python3
"""Agent 414 (campaign 47007690540:attempt:1, slot 4/10, HIGHER_ORDER_RESEARCH).

Bounded independent verification of the preceding process decision (IMPROVE):
does loading previous_decision=IMPROVE (vs blanking) improve the QUALITY or
DISCRIMINATION of the next bounded research action?

Process-layer only. No target interaction, no hidden-evaluator inference.
Adds one NEW discriminating measure beyond prior agents: the verbatim
re-issue RATE of the next task's primary_question, split by loaded decision.
"""
import json, glob, re, math, random
from collections import Counter, defaultdict

CAMP = "state/campaign"
random.seed(414)

def parse_result(path):
    fields = {}
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.rstrip("\n")
            m = re.match(r"^([A-Z_]+):\s?(.*)$", line)
            if m:
                fields[m.group(1)] = m.group(2).strip()
    return fields

tasks = {}
for p in sorted(glob.glob(f"{CAMP}/agent_*_TASK.json")):
    try:
        d = json.load(open(p, encoding="utf-8"))
    except Exception:
        continue
    tasks[d.get("agent_number")] = d

results = {}
for p in sorted(glob.glob(f"{CAMP}/agent_*_RESULT.md")):
    m = re.search(r"agent_(\d+)_RESULT\.md$", p)
    if not m:
        continue
    results[int(m.group(1))] = parse_result(p)

# ---- 1. My own task's frozen anchor ----
me = tasks.get(414, {})
sel = me.get("selection_basis", {})
prev_dec = (sel.get("previous_decision") or "").strip()
prev_tid = (sel.get("previous_task_id") or "").strip()
anchor = tasks.get(418, {})
anchor_sel = anchor.get("selection_basis", {})
anchor_selfref = (anchor.get("task_id") == anchor_sel.get("previous_task_id"))
anchor_campaign = anchor.get("campaign_id")
my_campaign = me.get("campaign_id")
frozen = {
    "my_task_id": me.get("task_id"),
    "my_campaign": my_campaign,
    "previous_decision": prev_dec,
    "previous_task_id": prev_tid,
    "anchor_agent": 418,
    "anchor_task_id": anchor.get("task_id"),
    "anchor_campaign": anchor_campaign,
    "anchor_self_referential": anchor_selfref,
    "anchor_is_foreign_campaign": (anchor_campaign != my_campaign),
}

# ---- 2. Template pool (distinct primary_question values) ----
pq_counter = Counter()
for a, d in tasks.items():
    pq = (d.get("primary_question") or "").strip()
    if pq:
        pq_counter[pq] += 1
template_pool = [{"question": q, "count": c} for q, c in pq_counter.most_common()]

# ---- 3. NEW measure: verbatim re-issue rate by loaded decision ----
# For each task, is its primary_question a verbatim duplicate of ANY strictly
# lower-numbered agent's primary_question (i.e. a re-issue of an earlier task)?
first_seen = {}
reissue = {}
for a in sorted(tasks):
    pq = (tasks[a].get("primary_question") or "").strip()
    if not pq:
        reissue[a] = None
        continue
    reissue[a] = pq in first_seen
    if pq not in first_seen:
        first_seen[pq] = a

def norm_dec(a):
    d = tasks.get(a, {}).get("selection_basis", {}) or {}
    v = (d.get("previous_decision") or "").strip().upper()
    return v if v else "BLANK"

by_dec = defaultdict(lambda: [0, 0])  # dec -> [reissued, total]
for a in sorted(tasks):
    r = reissue.get(a)
    if r is None:
        continue
    dec = norm_dec(a)
    by_dec[dec][1] += 1
    if r:
        by_dec[dec][0] += 1
reissue_by_decision = {
    dec: {"reissued": v[0], "total": v[1], "rate": round(v[0] / v[1], 4) if v[1] else None}
    for dec, v in sorted(by_dec.items())
}

# ---- 4. Quality null: IMPROVE vs BLANK positive-outcome rate ----
def is_positive(a):
    r = results.get(a)
    if not r:
        return None
    oc = (r.get("OUTCOME_CLASS") or "").strip().upper()
    dec = (r.get("DECISION") or "").strip().upper()
    return (oc == "NEW_EVIDENCE") or (dec in ("IMPROVE", "RETAIN"))

def group_stats(decision_filter):
    pos = tot = 0
    for a in tasks:
        if norm_dec(a) != decision_filter:
            continue
        p = is_positive(a)
        if p is None:
            continue
        tot += 1
        pos += 1 if p else 0
    return pos, tot

imp_pos, imp_tot = group_stats("IMPROVE")
blk_pos, blk_tot = group_stats("BLANK")

def chi2_2x2(a, b, c, d):
    n = a + b + c + d
    if n == 0:
        return 0.0, 1.0
    r1, r2 = a + b, c + d
    c1, c2 = a + c, b + d
    exp = [r1 * c1 / n, r1 * c2 / n, r2 * c1 / n, r2 * c2 / n]
    obs = [a, b, c, d]
    chi = sum((o - e) ** 2 / e for o, e in zip(obs, exp) if e > 0)
    # p via survival of chi2 df=1 (erfc approx)
    p = math.erfc(math.sqrt(chi / 2.0))
    return chi, p

# build 2x2: rows IMPROVE/BLANK, cols positive/not
imp_neg = imp_tot - imp_pos
blk_neg = blk_tot - blk_pos
chi, chip = chi2_2x2(imp_pos, imp_neg, blk_pos, blk_neg)

# permutation test on the 2x2 (IMPROVE vs BLANK | positive vs not)
def perm_p(a, b, c, d, nperm=20000):
    n = a + b + c + d
    if n == 0:
        return None
    labels = ["T"] * (a + b) + ["C"] * (c + d)  # T=IMPROVE, C=BLANK
    outcomes = [1] * (a + c) + [0] * (b + d)    # 1=positive
    obs = abs(a / (a + b) - c / (c + d)) if (a + b) and (c + d) else 0.0
    cnt = 0
    for _ in range(nperm):
        random.shuffle(labels)
        random.shuffle(outcomes)
        tp = sum(1 for l, o in zip(labels, outcomes) if l == "T" and o == 1)
        tn = sum(1 for l, o in zip(labels, outcomes) if l == "T")
        cp = sum(1 for l, o in zip(labels, outcomes) if l == "C" and o == 1)
        cn = sum(1 for l, o in zip(labels, outcomes) if l == "C")
        if tn and cn:
            diff = abs(tp / tn - cp / cn)
            if diff >= obs - 1e-12:
                cnt += 1
    return cnt / nperm

permp = perm_p(imp_pos, imp_neg, blk_pos, blk_neg)

quality = {
    "IMPROVE": {"positive": imp_pos, "total": imp_tot, "rate": round(imp_pos / imp_tot, 4) if imp_tot else None},
    "BLANK": {"positive": blk_pos, "total": blk_tot, "rate": round(blk_pos / blk_tot, 4) if blk_tot else None},
    "chi2": round(chi, 4), "chi2_p": round(chip, 4),
    "perm_p": round(permp, 4) if permp is not None else None,
    "nperm": 20000,
}

# ---- 5. Prior answers to THIS exact question ----
my_pq = (me.get("primary_question") or "").strip()
same_q = []
for a in sorted(tasks):
    if a == 414:
        continue
    if (tasks[a].get("primary_question") or "").strip() == my_pq:
        r = results.get(a, {})
        same_q.append({"agent": a, "outcome": r.get("OUTCOME_CLASS"), "decision": r.get("DECISION")})

out = {
    "session": "agent_414",
    "campaign": my_campaign,
    "frozen_anchor": frozen,
    "template_pool_size": len(template_pool),
    "template_pool": template_pool,
    "reissue_by_loaded_decision": reissue_by_decision,
    "quality_improve_vs_blank": quality,
    "prior_answers_same_question": same_q,
    "n_tasks": len(tasks),
    "n_results": len(results),
}
with open("state/campaign/agent_414_reissue_discrimination_results.json", "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=2)

print(json.dumps(out, indent=2))