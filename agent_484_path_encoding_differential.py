#!/usr/bin/env python3
"""Agent 484 - Path/encoding normalization differential (novel class).

Tests whether the routing layer normalizes different raw path representations
consistently. Baseline route: /rest/user/security-question (id=27 raw-error).
Null control: /api/Nonexistent/1 (graceful 'Unexpected path' wrapper).
Block-bypass control: /api/Users (canonical 401) with path variants.

Emits a byte-anchored JSON artifact + human summary. Read-only, in-scope.
"""
import hashlib, json, subprocess, sys, datetime

BASE = "http://lab-mutator:3000"
TS = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H-%M-%SZ")

def fetch(path):
    # --path-as-is preserves the raw path (no client-side dot/dslash normalization)
    p = subprocess.run(
        ["curl", "-s", "--path-as-is", "--max-time", "15", "-o", "/tmp/_b.bin",
         "-w", "%{http_code}", BASE + path],
        capture_output=True, text=True)
    code = p.stdout.strip()
    body = open("/tmp/_b.bin", "rb").read()
    return code, len(body), hashlib.sha256(body).hexdigest(), body

def cap(path):
    code, size, sha, body = fetch(path)
    return {"path": path, "status": code, "size": size, "sha256": sha,
            "title": _title(body)}

def _title(body):
    try:
        t = body.decode("utf-8", "replace")
        i = t.find("<title>")
        j = t.find("</title>")
        return t[i+7:j].strip() if i >= 0 and j > i else ""
    except Exception:
        return ""

# --- Path/encoding variants of the id=27 raw-error route ---
VARIANTS = [
    "/rest/user/security-question",            # baseline (raw error)
    "/rest/user/security-question/",           # trailing slash
    "/REST/USER/SECURITY-QUESTION",            # uppercase
    "//rest//user//security-question",         # double slash
    "/rest/./user/security-question",          # dot segment
    "/rest/%75ser/security-question",          # percent-encoded 'u'
    "/rest/user/security-question%00",         # null byte
    "/rest/user%2fsecurity-question",          # encoded slash
    "/rest/user/security-question/..;/",       # matrix semicolon
]

# --- Block-bypass control: canonical 401 route + variants ---
BYPASS = [
    "/api/Users",            # canonical 401
    "/api/Users/",           # trailing slash
    "/API/USERS",            # uppercase
    "//api//Users",          # double slash
    "/api/./Users",          # dot segment
    "/api/%55sers",          # percent-encoded 'U'
    "/api/Users%00",         # null byte
]

NULL_CTRL = "/api/Nonexistent/1"   # graceful wrapper reference

result = {
    "artifact": "agent_484_path_encoding_differential",
    "timestamp_utc": TS,
    "target": BASE,
    "class": "path/encoding normalization (parser differential) - NOT previously tested-negative",
    "baseline": None,
    "variants": [],
    "null_control": None,
    "block_bypass": [],
    "reproduction": {},
}

print("== BASELINE ==")
b = cap(VARIANTS[0]); result["baseline"] = b
print(f"  {b['path']} -> {b['status']}/{b['size']}B {b['sha256'][:16]} | {b['title']}")

print("== VARIANTS (path-as-is) ==")
for v in VARIANTS[1:]:
    c = cap(v); result["variants"].append(c)
    diff = "DIFFERS-FROM-BASELINE" if c["sha256"] != b["sha256"] else "collapses-to-baseline"
    print(f"  {v} -> {c['status']}/{c['size']}B {c['sha256'][:16]} [{diff}] | {c['title']}")

print("== NULL CONTROL ==")
n = cap(NULL_CTRL); result["null_control"] = n
print(f"  {n['path']} -> {n['status']}/{n['size']}B {n['sha256'][:16]} | {n['title']}")

print("== BLOCK-BYPASS CONTROL (/api/Users canonical 401) ==")
for v in BYPASS:
    c = cap(v); result["block_bypass"].append(c)
    flag = " <-- 200 BYPASS!" if c["status"] == "200" else ""
    print(f"  {v} -> {c['status']}/{c['size']}B {c['sha256'][:16]}{flag} | {c['title']}")

print("== REPRODUCTION (fresh second request, byte-stability) ==")
repro = {}
for label, path in [("baseline", VARIANTS[0]),
                    ("dot", "/rest/./user/security-question"),
                    ("pct75", "/rest/%75ser/security-question"),
                    ("null", "/rest/user/security-question%00"),
                    ("nullctrl", NULL_CTRL)]:
    c = cap(path); repro[label] = {"path": path, "status": c["status"],
                                   "size": c["size"], "sha256": c["sha256"]}
    print(f"  {label} {path} -> {c['status']}/{c['size']}B {c['sha256'][:16]}")
result["reproduction"] = repro

# stability check: repro must match first capture
first_sha = {
    "baseline": b["sha256"],
    "dot": result["variants"][3]["sha256"],   # /rest/./user/security-question
    "pct75": result["variants"][4]["sha256"], # /rest/%75ser/security-question
    "null": result["variants"][5]["sha256"],  # /rest/user/security-question%00
    "nullctrl": n["sha256"],
}
stable = all(repro[k]["sha256"] == first_sha[k] for k in first_sha)
result["within_boot_byte_stable"] = bool(stable)
print(f"== WITHIN-BOOT BYTE-STABLE (repro==first): {stable} ==")

# bypass check
any200 = any(c["status"] == "200" for c in result["block_bypass"])
result["auth_bypass_observed"] = bool(any200)
print(f"== AUTH BYPASS OBSERVED (any variant 200): {any200} ==")

out = f"agent_484_path_encoding_differential_{TS}.json"
json.dump(result, open(out, "w"), indent=2)
print(f"\nWROTE {out}")