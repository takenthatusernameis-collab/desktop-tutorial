#!/usr/bin/env python3
"""Agent 507 independent audit: reproduce 506's interleaved single-variable differential.
Distinguishes genuine reproducible learning (content) from activity (memo-only).
Body-only capture; single variable = Accept header; interleave to control order/state.
"""
import hashlib, json, os, urllib.request, urllib.error, datetime

TARGET = os.environ.get("SECURITY_RESEARCH_TARGET", "http://lab-mutator:3000")

def fetch(path, accept=None):
    url = TARGET.rstrip("/") + path
    req = urllib.request.Request(url, method="GET")
    if accept is not None:
        req.add_header("Accept", accept)
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            body = r.read()
            return r.status, body, r.headers.get("Content-Type")
    except urllib.error.HTTPError as e:
        body = e.read()
        return e.code, body, e.headers.get("Content-Type")

def sha(b):
    return hashlib.sha256(b).hexdigest()

# Interleaved order: P1,P2,P1,P2,P1  (single variable = Accept header)
plan = [
    ("P0_baseline", "/", None),
    ("P1_no_accept#1", "/rest/user/security-question", None),
    ("P2_accept_json#1", "/rest/user/security-question", "application/json"),
    ("P1_no_accept#2", "/rest/user/security-question", None),
    ("P2_accept_json#2", "/rest/user/security-question", "application/json"),
    ("P1_no_accept#3_fresh", "/rest/user/security-question", None),
    ("P3_null", "/api/Nonexistent/1", None),
]

results = []
for label, path, accept in plan:
    st, body, ct = fetch(path, accept)
    results.append({"label": label, "path": path, "accept": accept,
                    "status": st, "size": len(body), "sha256": sha(body),
                    "content_type": ct})

p1 = [r["sha256"] for r in results if r["label"].startswith("P1")]
p2 = [r["sha256"] for r in results if r["label"].startswith("P2")]
p1_status = [r["status"] for r in results if r["label"].startswith("P1")]
p2_status = [r["status"] for r in results if r["label"].startswith("P2")]

# 506 consensus anchors
CONSENSUS = {
    "P0_baseline": "aa97229042ece5a31ad318e31c256a15ec51a5005a5295580af6bcf6bdf36783",
    "P1_no_accept": "0b84d83c08cc28421da7b67c32d997676e490f8bd4016854f849200c2e11a90b",
    "P2_accept_json": "20eec46aa7555e7df9a45e29f3ef1a525bfc60e64645def1e662c629c0419b9e",
    "P3_null": "5b9004f21283f4ac5240d03066c6cd5d19aa7891c8f2d30011651dbbb01f3718",
}
by = {r["label"].split("#")[0]: r["sha256"] for r in results}
all_anchors_match = all(by.get(k) == v for k, v in CONSENSUS.items())

analysis = {
    "p1_hashes": p1, "p2_hashes": p2,
    "p1_stable": len(set(p1)) == 1,
    "p2_stable": len(set(p2)) == 1,
    "p1_status": p1_status, "p2_status": p2_status,
    "body_anchor_flips": (len(set(p1 + p2)) == 2 and len(set(p1)) == 1 and len(set(p2)) == 1),
    "status_constant": len(set(p1_status + p2_status)) == 1,
    "tracks_header_not_position": (len(set(p1)) == 1 and len(set(p2)) == 1
                                   and p1[0] != p2[0]),
    "all_anchors_match_vs_506": all_anchors_match,
}
analysis["discriminating"] = (analysis["body_anchor_flips"] and analysis["status_constant"]
                              and analysis["tracks_header_not_position"])

out = {
    "target": TARGET,
    "observed_utc": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
    "auditor": "agent_507",
    "results": results,
    "consensus_506": CONSENSUS,
    "analysis": analysis,
}
p = "/workspace/state/campaign/agent_507_prior_effect_audit_%s.json" % out["observed_utc"].replace(":", "").replace("-", "")
with open(p, "w") as f:
    json.dump(out, f, indent=2)
print(json.dumps({"artifact": p, "analysis": analysis}, indent=2))