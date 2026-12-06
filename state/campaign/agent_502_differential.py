import hashlib, json, os, urllib.request, urllib.error, datetime

TARGET = os.environ.get("SECURITY_RESEARCH_TARGET", "http://lab-mutator:3000")
OUT = "/workspace/state/campaign"
ts = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H-%M-%SZ")

def req(method, path, headers=None):
    url = TARGET + path
    r = urllib.request.Request(url, method=method)
    for k, v in (headers or {}).items():
        r.add_header(k, v)
    try:
        with urllib.request.urlopen(r, timeout=15) as resp:
            body = resp.read()
            return {"status": resp.status, "len": len(body),
                    "sha256": hashlib.sha256(body).hexdigest(),
                    "content_type": resp.headers.get("Content-Type", ""), "body": body}
    except urllib.error.HTTPError as e:
        body = e.read()
        return {"status": e.code, "len": len(body),
                "sha256": hashlib.sha256(body).hexdigest(),
                "content_type": e.headers.get("Content-Type", ""), "body": body}

def show(tag, r):
    print(f"{tag}: status={r['status']} len={r['len']} sha256={r['sha256']} ct={r['content_type']}")
    return {k: r[k] for k in ("status","len","sha256","content_type")}

results = {}
print(f"TARGET={TARGET}  ts={ts}")
results["baseline_root"] = show("P0 GET /", req("GET", "/"))
results["P1_no_accept"]  = show("P1 GET /rest/user/security-question (no Accept)", req("GET", "/rest/user/security-question"))
results["P2_accept_json"]= show("P2 GET /rest/user/security-question (Accept: application/json)", req("GET", "/rest/user/security-question", {"Accept":"application/json"}))
results["P3_null"]       = show("P3 GET /api/Nonexistent/1 (null control)", req("GET", "/api/Nonexistent/1"))
results["P1_repro"]      = show("P1-repro GET /rest/user/security-question (fresh)", req("GET", "/rest/user/security-question"))

p1, p2, p3 = results["P1_no_accept"], results["P2_accept_json"], results["P3_null"]
disc = {
  "single_variable_accept_flips_body": (p1["sha256"] != p2["sha256"] and p1["status"] == p2["status"]),
  "status_constant_across_accept": p1["status"] == p2["status"],
  "body_differs_across_accept": p1["sha256"] != p2["sha256"],
  "null_control_distinct": p3["sha256"] not in (p1["sha256"], p2["sha256"]),
  "p1_repro_byte_identical": p1["sha256"] == results["P1_repro"]["sha256"],
  "p1_matches_durable_anchor_0b84d83c": p1["sha256"].startswith("0b84d83c"),
  "p2_matches_durable_anchor_20eec46a": p2["sha256"].startswith("20eec46a"),
  "p3_matches_durable_anchor_5b9004f2": p3["sha256"].startswith("5b9004f2"),
}
results["discrimination"] = disc
print("DISCRIMINATION:", json.dumps(disc, indent=2))

with open(f"{OUT}/agent_502_differential_{ts}.json", "w") as f:
    json.dump({"ts": ts, "target": TARGET, "results": results}, f, indent=2)
print(f"WROTE {OUT}/agent_502_differential_{ts}.json")