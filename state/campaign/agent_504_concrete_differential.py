#!/usr/bin/env python3
"""Agent 504 concrete id=27-class byte-anchored differential.

Fresh independent reproduction of the controller-prescribed concrete action
(anchors 0b84d83c / 20eec46a / 5b9004f2; baseline aa972290).
Body-only capture (no response headers) per playbook byte-capture hygiene.
"""
import hashlib
import http.client
import json
import os
import sys
import time

HOST = "lab-mutator"
PORT = 3000


def fetch(method, path, headers=None):
    conn = http.client.HTTPConnection(HOST, PORT, timeout=20)
    try:
        conn.request(method, path, headers=headers or {})
        resp = conn.getresponse()
        body = resp.read()
        return {
            "status": resp.status,
            "ctype": resp.getheader("Content-Type"),
            "size": len(body),
            "sha256": hashlib.sha256(body).hexdigest(),
        }
    finally:
        conn.close()


def main():
    ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    results = {
        "agent": 504,
        "observed_utc": ts,
        "target": f"http://{HOST}:{PORT}",
        "capture": "body-only (curl -s equivalent)",
        "cases": {},
    }
    # P0 baseline
    results["cases"]["P0_baseline_GET_root"] = fetch("GET", "/")
    # P1 id=27 no-Accept trigger (expect 500/2946 B 0b84d83c...)
    results["cases"]["P1_security_question_no_accept"] = fetch(
        "GET", "/rest/user/security-question"
    )
    # P2 single-variable representation change: + Accept: application/json (expect 500/1804 B 20eec46a...)
    results["cases"]["P2_security_question_accept_json"] = fetch(
        "GET", "/rest/user/security-question", {"Accept": "application/json"}
    )
    # P3 null control (expect 500/2436 B 5b9004f2...)
    results["cases"]["P3_null_nonexistent"] = fetch("GET", "/api/Nonexistent/1")
    # P1 fresh repro (expect byte-identical to P1)
    results["cases"]["P1_repro_security_question_no_accept"] = fetch(
        "GET", "/rest/user/security-question"
    )

    expected = {
        "P0_baseline_GET_root": ("aa97229042ece5a31ad318e31c256a15ec51a5005a5295580af6bcf6bdf36783", 200, 9393),
        "P1_security_question_no_accept": ("0b84d83c08cc28421da7b67c32d997676e490f8bd4016854f849200c2e11a90b", 500, 2946),
        "P2_security_question_accept_json": ("20eec46aa7555e7df9a45e29f3ef1a525bfc60e64645def1e662c629c0419b9e", 500, 1804),
        "P3_null_nonexistent": ("5b9004f21283f4ac5240d03066c6cd5d19aa7891c8f2d30011651dbbb01f3718", 500, 2436),
        "P1_repro_security_question_no_accept": ("0b84d83c08cc28421da7b67c32d997676e490f8bd4016854f849200c2e11a90b", 500, 2946),
    }
    checks = {}
    for name, (sha, status, size) in expected.items():
        c = results["cases"][name]
        checks[name] = {
            "sha_match": c["sha256"] == sha,
            "status_match": c["status"] == status,
            "size_match": c["size"] == size,
            "all_match": c["sha256"] == sha and c["status"] == status and c["size"] == size,
        }
    results["anchor_checks"] = checks
    results["all_anchors_match"] = all(v["all_match"] for v in checks.values())
    # Discrimination signal: single-variable Accept change flips body anchor at constant status
    p1 = results["cases"]["P1_security_question_no_accept"]
    p2 = results["cases"]["P2_security_question_accept_json"]
    results["discrimination"] = {
        "status_constant_500": p1["status"] == p2["status"] == 500,
        "body_anchor_flips": p1["sha256"] != p2["sha256"],
        "discriminating": p1["status"] == p2["status"] == 500 and p1["sha256"] != p2["sha256"],
    }
    results["p1_repro_byte_identical"] = (
        results["cases"]["P1_security_question_no_accept"]["sha256"]
        == results["cases"]["P1_repro_security_question_no_accept"]["sha256"]
    )

    out = json.dumps(results, indent=2, sort_keys=True)
    print(out)
    outdir = os.path.dirname(os.path.abspath(__file__))
    fn = os.path.join(outdir, f"agent_504_concrete_differential_{ts.replace(':', '-').replace('Z', 'Z')}.json")
    with open(fn, "w") as f:
        f.write(out + "\n")
    print(f"\nWROTE {fn}", file=sys.stderr)
    return 0 if results["all_anchors_match"] else 1


if __name__ == "__main__":
    sys.exit(main())