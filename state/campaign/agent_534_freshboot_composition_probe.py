#!/usr/bin/env python3
"""Agent 534 (slot 4/10): fresh-session stability test of the filter-composition rule.

Preceding decision under test: Agent 533 RETAIN (content verified at
2026-12-12T04:33:52Z; NEXT prescribed: 'Slot 4 tests fresh-boot stability
of the filter-composition rule (distinct-param AND vs same-param OR) with
one decisive probe; do not re-audit propagation.').

Design (predeclared in this file BEFORE any target contact this session):
- This session is a fresh Kilo process/container that has made zero target
  requests so far -> operational fresh-boot proxy (target cannot be rebooted
  by the worker; container-restart stability remains UNVERIFIED, see RESULT).
- Absolute-stability expectations taken from Agent 532 out.json
  (observed_at 2026-12-12T04:29:24Z), independently reproduced by 533:
    baseline 116 sha9cd7ed12; solved=true [27,97]; d1=13; d2=19;
    solved&difficulty=2 -> 0 sha20bc1392 both orders;
    difficulty=1&difficulty=2 -> 32 sha b3420d2c both orders;
    null ?search=zzzz == baseline.
- Rule-stability checks are computed from THIS session's single-filter sets,
  so a drift in the known-volatile dynamic 'solved' set (durable record:
  [27,76,97] on an earlier boot vs [27,97] later) cannot falsely falsify
  the composition rule, nor falsely confirm it:
    cross == (solved ∩ d2); dup == (d1 ∪ d2); both order-invariant;
    null ignored == baseline.
Discriminating outcomes:
  A absolute+rule stable -> RETAIN supported across fresh session.
  B absolute drift but rule holds wrt current singles -> rule stable, data volatile.
  C composition relation breaks -> rule falsified on fresh session/boot.
  D target unreachable/error -> non-discriminating (INFRASTRUCTURE_FAILURE).
Read-only GETs only to $SECURITY_RESEARCH_TARGET (authorized lab-mutator).
"""
import json, hashlib, urllib.request, urllib.error, datetime, os, sys

BASE = os.environ.get("SECURITY_RESEARCH_TARGET", "http://lab-mutator:3000").rstrip("/")

# Expectations from Agent 532 (predeclared before this session's first request)
EXP = {
    "/api/Challenges/": {"sha256_16": "9cd7ed12ce600927", "count": 116},
    "/api/Challenges/?solved=true": {"sha256_16": "4231cd7facfe8552", "ids": [27, 97]},
    "/api/Challenges/?difficulty=1": {"sha256_16": "58d3ad6726e3bc1e", "count": 13},
    "/api/Challenges/?difficulty=2": {"sha256_16": "117d2f97c50cd3e9", "count": 19},
    "/api/Challenges/?solved=true&difficulty=2": {"sha256_16": "20bc1392a17b383b", "count": 0},
    "/api/Challenges/?difficulty=2&solved=true": {"sha256_16": "20bc1392a17b383b", "count": 0},
    "/api/Challenges/?difficulty=1&difficulty=2": {"sha256_16": "b3420d2cabe6c4d1", "count": 32},
    "/api/Challenges/?difficulty=2&difficulty=1": {"sha256_16": "b3420d2cabe6c4d1", "count": 32},
    "/api/Challenges/?search=zzzz_nonexistent_999": {"sha256_16": "9cd7ed12ce600927", "count": 116},
}
PROBES = list(EXP.keys())

def fetch(path):
    req = urllib.request.Request(BASE + path, headers={}, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            body, st = r.read(), r.status
    except urllib.error.HTTPError as e:
        body, st = e.read(), e.code
    except Exception as e:  # transport error: preserve, do not interpret as target behavior
        return {"path": path, "error": repr(e), "status": None, "bytes": None,
                "sha256_16": None, "count": None, "ids": None}
    ids = None
    try:
        ids = sorted(c.get("id") for c in json.loads(body).get("data", []))
    except Exception:
        pass
    return {"path": path, "status": st, "bytes": len(body),
            "sha256_16": hashlib.sha256(body).hexdigest()[:16],
            "count": len(ids) if ids is not None else None, "ids": ids}

def main():
    probes = [fetch(p) for p in PROBES]
    by = {r["path"]: r for r in probes}
    reachable = all(r["status"] == 200 and r["ids"] is not None for r in probes)
    absolute = {}
    for p, e in EXP.items():
        r = by[p]
        absolute[p] = bool(r["sha256_16"] == e.get("sha256_16")
                           and (r["ids"] == e["ids"] if "ids" in e else r["count"] == e.get("count")))
    solved = set(by["/api/Challenges/?solved=true"]["ids"] or [])
    d1 = set(by["/api/Challenges/?difficulty=1"]["ids"] or [])
    d2 = set(by["/api/Challenges/?difficulty=2"]["ids"] or [])
    cross = set(by["/api/Challenges/?solved=true&difficulty=2"]["ids"] or [])
    dup = set(by["/api/Challenges/?difficulty=1&difficulty=2"]["ids"] or [])
    rule = {
        "cross_equals_current_intersection": cross == (solved & d2),
        "cross_order_invariant_sha": by["/api/Challenges/?solved=true&difficulty=2"]["sha256_16"] == by["/api/Challenges/?difficulty=2&solved=true"]["sha256_16"],
        "dup_equals_current_union": dup == (d1 | d2),
        "dup_order_invariant_sha": by["/api/Challenges/?difficulty=1&difficulty=2"]["sha256_16"] == by["/api/Challenges/?difficulty=2&difficulty=1"]["sha256_16"],
        "null_equals_baseline_sha": by["/api/Challenges/?search=zzzz_nonexistent_999"]["sha256_16"] == by["/api/Challenges/"]["sha256_16"],
    }
    if not reachable:
        verdict = "NON_DISCRIMINATING_TRANSPORT_OR_TARGET_ERROR"
    elif all(rule.values()) and all(absolute.values()):
        verdict = "A_absolute_and_rule_stable_fresh_session"
    elif all(rule.values()):
        verdict = "B_rule_stable_absolute_drift"
    else:
        verdict = "C_composition_rule_broken_fresh_session"
    out = {"task": "agent-534-freshboot-composition-probe", "target": BASE,
           "observed_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "predecessor_expectations": "agent_532_conjunctive_filter_test_out.json (2026-12-12T04:29:24Z), reproduced by agent 533 at 04:33:52Z",
           "probes": probes,
           "absolute_match_532": absolute,
           "all_absolute_match": all(absolute.values()),
           "rule_checks_current_sets": rule,
           "all_rule_checks_pass": all(rule.values()),
           "current_sets": {"solved": sorted(solved), "d1_count": len(d1), "d2_count": len(d2),
                            "intersection_solved_d2": sorted(solved & d2), "union_d1_d2_count": len(d1 | d2)},
           "verdict": verdict}
    dest = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "agent_534_freshboot_composition_probe_out.json")
    with open(dest, "w") as f:
        json.dump(out, f, indent=1)
    print(f"wrote {dest}")
    for r in probes:
        print(f"{r['path']:55s} status={r['status']} bytes={r['bytes']} count={r['count']} sha={r['sha256_16']} err={r.get('error')}")
    print("absolute_match:", absolute)
    print("rule:", rule)
    print("current_sets:", out["current_sets"])
    print("VERDICT:", verdict)
    return 0 if verdict.startswith(("A_", "B_")) else 1

if __name__ == "__main__":
    sys.exit(main())
