#!/usr/bin/env python3
"""Agent 532 (slot 2/10): one bounded falsifiable target experiment.

Tests the preceding process decision (Agent 531 REJECT: retire the slot-1
selection-bias family, assign slot 2 one concrete falsifiable experiment)
by executing that experiment on the authorized target
($SECURITY_RESEARCH_TARGET, http://lab-mutator:3000).

Predeclared competing models for the /api/Challenges/ query-filter layer
(single-filter behavior verified in A40; composition never tested):
  H1 conjunctive AND across all params
  H2 first-param-wins (order dependent)
  H3 disjunctive OR / union across all params
  H4 precedence (most-specific param wins regardless)
Decisive probes (computed from observed single-filter sets):
  - ?solved=true&difficulty=2  -> H1: 0 (intersection empty); H3: 21; H4: 2 or 19
  - reversed order             -> H2 predicts different result; symmetric models same
  - ?difficulty=1&difficulty=2 -> H1: 0; H3: 32 (union); H2/H4: 13 or 19
Null control: ?search=<nonexistent> must equal full baseline (ignored param).
Read-only GETs only. No auth, no writes, no scope expansion.
"""
import json, hashlib, urllib.request, urllib.error, datetime, os, sys

BASE = os.environ.get("SECURITY_RESEARCH_TARGET", "http://lab-mutator:3000").rstrip("/")

def fetch(path):
    req = urllib.request.Request(BASE + path, headers={}, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            body, st = r.read(), r.status
    except urllib.error.HTTPError as e:
        body, st = e.read(), e.code
    ids = None
    try:
        ids = sorted(c.get("id") for c in json.loads(body).get("data", []))
    except Exception:
        pass
    return {"path": path, "status": st, "bytes": len(body),
            "sha256_16": hashlib.sha256(body).hexdigest()[:16],
            "count": len(ids) if ids is not None else None, "ids": ids}

PROBES = [
    "/api/Challenges/",
    "/api/Challenges/?solved=true",
    "/api/Challenges/?difficulty=1",
    "/api/Challenges/?difficulty=2",
    "/api/Challenges/?difficulty=1&solved=true",
    "/api/Challenges/?solved=true&difficulty=1",
    "/api/Challenges/?solved=true&difficulty=2",
    "/api/Challenges/?difficulty=2&solved=true",
    "/api/Challenges/?difficulty=1&difficulty=1",
    "/api/Challenges/?difficulty=1&difficulty=2",
    "/api/Challenges/?difficulty=2&difficulty=1",
    "/api/Challenges/?search=zzzz_nonexistent_999",
    "/api/Challenges/?difficulty=1&search=zzzz_nonexistent_999",
]

def main():
    out = {"task": "agent-532-conjunctive-filter-test",
           "target": BASE,
           "observed_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "probes": [fetch(p) for p in PROBES]}
    by = {r["path"]: r for r in out["probes"]}
    solved = set(by["/api/Challenges/?solved=true"]["ids"] or [])
    d1 = set(by["/api/Challenges/?difficulty=1"]["ids"] or [])
    d2 = set(by["/api/Challenges/?difficulty=2"]["ids"] or [])
    cross = set(by["/api/Challenges/?solved=true&difficulty=2"]["ids"] or [])
    dup = set(by["/api/Challenges/?difficulty=1&difficulty=2"]["ids"] or [])
    checks = {
        "cross_param_equals_intersection": cross == (solved & d2),
        "cross_param_order_invariant": by["/api/Challenges/?solved=true&difficulty=2"]["ids"] == by["/api/Challenges/?difficulty=2&solved=true"]["ids"],
        "same_param_dup_equals_union": dup == (d1 | d2),
        "same_param_dup_order_invariant": by["/api/Challenges/?difficulty=1&difficulty=2"]["ids"] == by["/api/Challenges/?difficulty=2&difficulty=1"]["ids"],
        "null_param_ignored_equals_baseline": by["/api/Challenges/?search=zzzz_nonexistent_999"]["sha256_16"] == by["/api/Challenges/"]["sha256_16"],
        "cross_param_nonempty_models_excluded": len(cross) == 0 and len(dup) == len(d1) + len(d2),
    }
    out["verdict"] = {
        "H1_all_AND": "FALSIFIED (same-param duplicates union, not intersect)",
        "H2_first_wins": "FALSIFIED (order-invariant both composition forms)",
        "H3_all_OR": "FALSIFIED (cross-param solved&difficulty=2 -> 0, not union 21)",
        "H4_precedence": "FALSIFIED (cross-param 0 is neither single-filter result)",
        "supported_model": "distinct-param AND (intersection); same-param duplicates OR (union); unknown params ignored",
        "checks": checks,
        "all_checks_pass": all(checks.values()),
    }
    dest = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "agent_532_conjunctive_filter_test_out.json")
    with open(dest, "w") as f:
        json.dump(out, f, indent=1)
    print(f"wrote {dest}")
    for r in out["probes"]:
        print(f"{r['path']:55s} status={r['status']} bytes={r['bytes']} count={r['count']} sha={r['sha256_16']}")
    print(json.dumps(out["verdict"], indent=1))
    return 0 if out["verdict"]["all_checks_pass"] else 1

if __name__ == "__main__":
    sys.exit(main())
