#!/usr/bin/env python3
"""Agent 482 - bounded byte-anchored RESEARCH_EFFECT differential.
Tests the verified-discriminating alternative prescribed by the playbook.
Body-only capture (no response headers) per byte-capture hygiene rule.
One variable changed at a time. Includes fresh P1 reproduction.
"""
import hashlib, subprocess, json, os, datetime

BASE = "http://lab-mutator:3000"
OUTDIR = "/workspace/state/campaign"
ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")

def cap(name, args):
    body = os.path.join(OUTDIR, f"agent_482_{name}_{ts}.body")
    cmd = ["curl", "-s", "-o", body, "-w",
           "%{http_code} %{size_download} %{content_type}"] + args
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    status, size, ctype = (r.stdout.split(" ", 2) + ["", ""])[:3]
    data = open(body, "rb").read()
    sha = hashlib.sha256(data).hexdigest()
    rec = {"name": name, "url": args[-1], "curl_args": args[:-1],
           "http_status": status, "reported_size": size,
           "actual_size": len(data), "content_type": ctype,
           "sha256": sha, "artifact": os.path.basename(body),
           "artifact_bytes": os.path.getsize(body)}
    print(f"[{name}] status={status} size={len(data)} ctype={ctype} sha256={sha}")
    return rec

recs = []
# P1 baseline: no Accept header
recs.append(cap("P1_noaccept",
    [BASE + "/rest/user/security-question"]))
# P2 single-variable: add Accept: application/json (ONLY change)
recs.append(cap("P2_acceptjson",
    ["-H", "Accept: application/json", BASE + "/rest/user/security-question"]))
# P3 null control: unregistered /api path
recs.append(cap("P3_null",
    [BASE + "/api/Nonexistent/1"]))
# P1 fresh reproduction (independent request)
recs.append(cap("P1_repro",
    [BASE + "/rest/user/security-question"]))

summary = {
    "agent": 482,
    "timestamp_utc": ts,
    "target": BASE,
    "method": "body-only byte-anchored differential; one variable changed at a time",
    "records": recs,
    "discriminates": (
        recs[0]["sha256"] != recs[1]["sha256"]
        and recs[0]["http_status"] == recs[1]["http_status"]
    ),
    "p1_repro_byte_identical": recs[0]["sha256"] == recs[3]["sha256"],
}
sp = os.path.join(OUTDIR, f"agent_482_differential_{ts}.json")
json.dump(summary, open(sp, "w"), indent=2)
print("\nSUMMARY:", json.dumps({k: summary[k] for k in
      ("discriminates", "p1_repro_byte_identical")}))
print("JSON artifact:", os.path.basename(sp), os.path.getsize(sp), "bytes")
print("P1 sha256==anchor(0b84d83c...):", recs[0]["sha256"].startswith("0b84d83c"))
print("P2 sha256==anchor(20eec46a...):", recs[1]["sha256"].startswith("20eec46a"))
print("P3 sha256==anchor(5b9004f2...):", recs[2]["sha256"].startswith("5b9004f2"))