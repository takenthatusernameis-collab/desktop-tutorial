#!/usr/bin/env python3
"""Agent 506 fresh independent differential.

Purpose: empirically test the preceding process decision (505 RETAIN of the
concrete id=27-class byte-anchored differential) by executing that concrete
RESEARCH_EFFECT action fresh and measuring the QUALITY of its discrimination.

Discriminating design (not a plain re-reproduction): the single-variable pair
(no-Accept vs Accept:application/json) is INTERLEAVED so that any body-anchor
change can be attributed to the Accept header rather than to request order or
intra-session state drift. If the body anchor tracks the header regardless of
position, discrimination is causally attributable to the single variable
(high quality). If it tracks position instead, the "discrimination" is an
order/state artifact (low quality) and the RETAIN is not justified.

Body-only capture (no response headers) per playbook byte-capture hygiene.
"""
import hashlib
import json
import os
import sys
import urllib.request
import urllib.error

TARGET = os.environ.get("SECURITY_RESEARCH_TARGET", "http://lab-mutator:3000")


def fetch(path, accept=None):
    url = TARGET.rstrip("/") + path
    req = urllib.request.Request(url, method="GET")
    if accept is not None:
        req.add_header("Accept", accept)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            body = resp.read()
            status = resp.status
            ctype = resp.headers.get("Content-Type", "")
    except urllib.error.HTTPError as e:
        body = e.read()
        status = e.code
        ctype = e.headers.get("Content-Type", "") if e.headers else ""
    except Exception as e:  # noqa: BLE001
        return {"path": path, "accept": accept, "error": repr(e)}
    return {
        "path": path,
        "accept": accept,
        "status": status,
        "size": len(body),
        "sha256": hashlib.sha256(body).hexdigest(),
        "content_type": ctype,
    }


def main():
    # Durable consensus anchors from prior verified sessions (502/504/505).
    consensus = {
        "P0_baseline": "aa97229042ece5a31ad318e31c256a15ec51a5005a5295580af6bcf6bdf36783",
        "P1_no_accept": "0b84d83c08cc28421da7b67c32d997676e490f8bd4016854f849200c2e11a90b",
        "P2_accept_json": "20eec46aa7555e7df9a45e29f3ef1a525bfc60e64645def1e662c629c0419b9e",
        "P3_null": "5b9004f21283f4ac5240d03066c6cd5d19aa7891c8f2d30011651dbbb01f3718",
    }

    seq = []
    # P0 baseline
    seq.append(("P0_baseline", fetch("/")))
    # Interleaved single-variable pair: order controls for state/position confounds
    seq.append(("P1_no_accept#1", fetch("/rest/user/security-question")))
    seq.append(("P2_accept_json#1", fetch("/rest/user/security-question", accept="application/json")))
    seq.append(("P1_no_accept#2", fetch("/rest/user/security-question")))
    seq.append(("P2_accept_json#2", fetch("/rest/user/security-question", accept="application/json")))
    seq.append(("P1_no_accept#3_fresh", fetch("/rest/user/security-question")))
    # Null control: unregistered route, graceful wrapper
    seq.append(("P3_null", fetch("/api/Nonexistent/1")))

    results = [{"label": lbl, **r} for lbl, r in seq]

    # Analysis: does body anchor track the Accept header regardless of position?
    p1_hashes = [r["sha256"] for lbl, r in seq if lbl.startswith("P1") and "sha256" in r]
    p2_hashes = [r["sha256"] for lbl, r in seq if lbl.startswith("P2") and "sha256" in r]
    p1_status = [r["status"] for lbl, r in seq if lbl.startswith("P1") and "status" in r]
    p2_status = [r["status"] for lbl, r in seq if lbl.startswith("P2") and "status" in r]

    p1_stable = len(set(p1_hashes)) == 1
    p2_stable = len(set(p2_hashes)) == 1
    body_flips = bool(p1_hashes) and bool(p2_hashes) and (p1_hashes[0] != p2_hashes[0])
    status_constant = len(set(p1_status + p2_status)) == 1

    # Order-confound check: P1 and P2 alternate but each stays internally stable.
    # If p1_stable and p2_stable and body_flips -> tracks header, not position.
    tracks_header = p1_stable and p2_stable and body_flips

    all_anchors_match = (
        consensus["P0_baseline"] in {r.get("sha256") for lbl, r in seq if lbl == "P0_baseline"}
        and consensus["P1_no_accept"] in set(p1_hashes)
        and consensus["P2_accept_json"] in set(p2_hashes)
        and consensus["P3_null"] in {r.get("sha256") for lbl, r in seq if lbl == "P3_null"}
    )

    summary = {
        "target": TARGET,
        "observed_utc": os.environ.get("OBSERVED_UTC", ""),
        "consensus": consensus,
        "results": results,
        "analysis": {
            "p1_hashes": p1_hashes,
            "p2_hashes": p2_hashes,
            "p1_stable": p1_stable,
            "p2_stable": p2_stable,
            "p1_status": p1_status,
            "p2_status": p2_status,
            "body_anchor_flips": body_flips,
            "status_constant": status_constant,
            "tracks_header_not_position": tracks_header,
            "all_anchors_match": all_anchors_match,
            "discriminating": tracks_header and status_constant and all_anchors_match,
        },
    }
    print(json.dumps(summary, indent=2))
    return 0 if summary["analysis"]["discriminating"] else 1


if __name__ == "__main__":
    sys.exit(main())