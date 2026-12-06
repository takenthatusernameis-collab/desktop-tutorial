#!/usr/bin/env python3
"""Agent 494 concrete byte-anchored differential (id=27 error-handling surface).

Tests the discriminating alternative prescribed by agents 491/492/493:
retire the converged meta-audit family and run a concrete falsifiable target
experiment. Single-variable representation change (Accept header) at constant
route; null control on an unregistered path.

Captures response BODY only for byte anchoring (per playbook: header inclusion
changes the hash), plus status + content-type for class classification.
"""
import hashlib
import json
import subprocess
import time

TARGET = "http://lab-mutator:3000"


def probe(name, path, accept=None):
    url = TARGET + path
    cmd = ["curl", "-s", "-D", "-", "--max-time", "20"]
    if accept is not None:
        cmd += ["-H", "Accept: " + accept]
    cmd.append(url)
    out = subprocess.run(cmd, capture_output=True, text=True).stdout
    # split headers/body on first blank line
    if "\r\n\r\n" in out:
        head, body = out.split("\r\n\r\n", 1)
    elif "\n\n" in out:
        head, body = out.split("\n\n", 1)
    else:
        head, body = "", out
    status = None
    ctype = None
    for line in head.splitlines():
        if line.upper().startswith("HTTP/"):
            parts = line.split()
            if len(parts) >= 2:
                status = parts[1]
        if line.lower().startswith("content-type:"):
            ctype = line.split(":", 1)[1].strip()
    body_bytes = body.encode("utf-8", "surrogateescape")
    rec = {
        "name": name,
        "method": "GET",
        "path": path,
        "accept": accept,
        "status": status,
        "content_type": ctype,
        "body_size": len(body_bytes),
        "body_sha256": hashlib.sha256(body_bytes).hexdigest(),
        "body_prefix": body[:120],
    }
    return rec


def main():
    ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    results = {
        "agent": 494,
        "observed_utc": ts,
        "target": TARGET,
        "hypothesis": (
            "H1: a single-variable request-representation change (Accept header) "
            "flips the error body at constant 500 status => the concrete prescribed "
            "differential discriminates (research action is discriminating)."
        ),
        "null_hypothesis": (
            "H0: Accept header has no effect => body identical => non-discriminating."
        ),
        "probes": [],
    }
    # P1 baseline (no Accept) + fresh repro
    results["probes"].append(probe("P1_baseline_no_accept",
                                   "/rest/user/security-question", None))
    results["probes"].append(probe("P1_repro_no_accept",
                                   "/rest/user/security-question", None))
    # P2 single-variable: only Accept changes
    results["probes"].append(probe("P2_accept_json",
                                   "/rest/user/security-question",
                                   "application/json"))
    # P3 null control: unregistered path (graceful wrapper)
    results["probes"].append(probe("P3_null_nonexistent",
                                   "/api/Nonexistent/1", None))

    p = {r["name"]: r for r in results["probes"]}
    p1, p1r, p2, p3 = (p["P1_baseline_no_accept"], p["P1_repro_no_accept"],
                       p["P2_accept_json"], p["P3_null_nonexistent"])
    results["checks"] = {
        "P1_repro_byte_identical": p1["body_sha256"] == p1r["body_sha256"],
        "P1_status": p1["status"],
        "P2_status": p2["status"],
        "status_constant_500": p1["status"] == p2["status"] == "500",
        "body_flips_with_accept": p1["body_sha256"] != p2["body_sha256"],
        "ctype_P1": p1["content_type"],
        "ctype_P2": p2["content_type"],
        "null_control_graceful": p3["status"] == "500"
        and "Unexpected path" in p3["body_prefix"],
    }
    results["verdict"] = (
        "DISCRIMINATING" if (
            results["checks"]["P1_repro_byte_identical"]
            and results["checks"]["status_constant_500"]
            and results["checks"]["body_flips_with_accept"]
            and results["checks"]["null_control_graceful"]
        ) else "NON_DISCRIMINATING_OR_INCONCLUSIVE"
    )
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()