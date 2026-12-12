#!/usr/bin/env python3
# agent-536 harness: written BEFORE any target request this session.
# Purpose: test preceding RETAIN (agent 535) non-circularly.
# 535 prescribed: do NOT re-probe composition on this boot (already 3x
# reproduced 532/533/534); final synthesis decides promotion + true
# fresh-boot test on a new boot.
# This session instead runs ONE non-composition concrete differential
# (id=27 Accept single-variable pair, interleaved A,B,A,B,A + null + baseline)
# with predeclared mutually exclusive outcomes. No /api/Challenges/ filter
# composition probes are issued (out of scope this session).
#
# Predeclared outcomes:
#  A_DISCRIMINATING: all durable anchors match byte-exactly, flip tracks
#     header not position, status constant 500, null == graceful anchor,
#     baseline == 200 anchor. -> preceding RETAIN prescription helped:
#     a fresh concrete discriminating action was executable and yielded
#     new-session evidence; retain.
#  B_PARTIAL/DRIFT: status/class holds but bytes differ from durable
#     anchors (e.g. transient first-request variance or boot drift).
#     -> RETAIN does not cleanly validate; mark UNVERIFIED with re-open.
#  C_NONDISCR_IMATING: flip absent / position-confounded / transport fail.
#     -> RETAIN prescription failed to produce discriminating action here;
#     supports REJECT of further identical RETAINs.
import urllib.request, urllib.error, hashlib, json, sys, datetime

TARGET = "http://lab-mutator:3000"
OUT_PATH = "state/campaign/agent_536_prior_retain_differential_out.json"

EXPECTED = {
    "P0_baseline":  {"path": "/", "status": 200, "bytes": 9393, "sha256_16": "aa972290"},
    "P1_noaccept":  {"path": "/rest/user/security-question", "status": 500, "bytes": 2946, "sha256_16": "0b84d83c08cc2842"},
    "P2_acceptjson":{"path": "/rest/user/security-question", "status": 500, "bytes": 1804, "sha256_16": "20eec46aa7555e7d"},
    "P3_null":      {"path": "/api/Nonexistent/1", "status": 500, "bytes": 2436, "sha256_16": "5b9004f21283f4ac"},
}

def fetch(path, headers=None):
    req = urllib.request.Request(TARGET + path, headers=headers or {}, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            body = r.read()
            return {"path": path, "headers": headers or {}, "status": r.status,
                    "content_type": r.headers.get("Content-Type"),
                    "bytes": len(body), "sha256_16": hashlib.sha256(body).hexdigest()[:16],
                    "sha256": hashlib.sha256(body).hexdigest()}
    except urllib.error.HTTPError as e:
        body = e.read()
        return {"path": path, "headers": headers or {}, "status": e.code,
                "content_type": e.headers.get("Content-Type"),
                "bytes": len(body), "sha256_16": hashlib.sha256(body).hexdigest()[:16],
                "sha256": hashlib.sha256(body).hexdigest()}
    except Exception as e:
        return {"path": path, "headers": headers or {}, "status": 0,
                "error": type(e).__name__ + ":" + str(e), "bytes": 0, "sha256_16": ""}

def main():
    observed_at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    seq = []
    # Interleaved: P1,P2,P1,P2,P1 then P3 null then P0 baseline (playbook agent_506 rule)
    plan = [
        ("P1_noaccept", "/rest/user/security-question", {}),
        ("P2_acceptjson", "/rest/user/security-question", {"Accept": "application/json"}),
        ("P1_noaccept", "/rest/user/security-question", {}),
        ("P2_acceptjson", "/rest/user/security-question", {"Accept": "application/json"}),
        ("P1_noaccept", "/rest/user/security-question", {}),
        ("P3_null", "/api/Nonexistent/1", {}),
        ("P0_baseline", "/", {}),
    ]
    for label, path, hdrs in plan:
        r = fetch(path, hdrs)
        r["label"] = label
        seq.append(r)
    p1 = [r for r in seq if r["label"] == "P1_noaccept"]
    p2 = [r for r in seq if r["label"] == "P2_acceptjson"]
    p3 = [r for r in seq if r["label"] == "P3_null"][0]
    p0 = [r for r in seq if r["label"] == "P0_baseline"][0]

    def matches(r, key):
        e = EXPECTED[key]
        return r["status"] == e["status"] and r["bytes"] == e["bytes"] and r["sha256_16"] == e["sha256_16"]

    all_p1 = all(matches(r, "P1_noaccept") for r in p1)
    all_p2 = all(matches(r, "P2_acceptjson") for r in p2)
    p1_stable = len(set(r["sha256_16"] for r in p1)) == 1
    p2_stable = len(set(r["sha256_16"] for r in p2)) == 1
    flip = p1[0]["sha256_16"] != p2[0]["sha256_16"]
    status_const = all(r["status"] == 500 for r in p1 + p2)
    null_ok = matches(p3, "P3_null")
    base_ok = matches(p0, "P0_baseline")
    tracks_header = p1_stable and p2_stable and flip

    if all_p1 and all_p2 and null_ok and base_ok and tracks_header and status_const:
        verdict = "A_DISCRIMINATING"
    elif p1 and p2 and all(r["status"] == 500 for r in p1 + p2) and tracks_header:
        verdict = "B_PARTIAL_DRIFT_class_holds_bytes_differ"
    else:
        verdict = "C_NONDISCR_IMATING_or_transport"

    out = {
        "task": "agent-536-prior-retain-differential",
        "target": TARGET,
        "observed_at": observed_at,
        "predecessor": "agent_535 RESULT RETAIN (slot5); boundary 535_RESULT->536_TASK +0.063s just-in-time, valid nested pointer task-535 RETAIN",
        "design": "interleaved A,B,A,B,A single-variable Accept pair on /rest/user/security-question + null /api/Nonexistent/1 + baseline / ; NO composition probes this session per 535 NEXT",
        "expected_anchors": EXPECTED,
        "sequence": seq,
        "checks": {"all_p1_match": all_p1, "all_p2_match": all_p2, "p1_stable": p1_stable,
                   "p2_stable": p2_stable, "flip": flip, "status_constant_500": status_const,
                   "null_match": null_ok, "baseline_match": base_ok,
                   "tracks_header_not_position": tracks_header},
        "verdict": verdict,
    }
    with open(OUT_PATH, "w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps({"observed_at": observed_at, "verdict": verdict, "checks": out["checks"]}, indent=1))
    print("wrote", OUT_PATH)

if __name__ == "__main__":
    main()
