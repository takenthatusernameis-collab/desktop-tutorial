import urllib.request, urllib.error, hashlib, json, os, datetime
BASE=os.environ.get("SECURITY_RESEARCH_TARGET","http://lab-mutator:3000").rstrip("/")
ts=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
# Predeclared BEFORE any request this session:
# Question: does the URL-decoding / filter layer treat a percent-encoded key value
# as the decoded string (models: decode-then-match) or as the raw literal (no-decode)?
# M1 decode: ?key=%65rrorHandlingChallenge -> n=1 [27] bytes 570 sha ad98e4ff (==552 P1 byte-identical)
# M2 no-decode: raw literal matches no key -> n=0 30B sha 20bc1392
# M3 reject/error or ignore -> status!=200 or n=116 baseline
ENC65="/api/Challenges/?key=%65rrorHandlingChallenge"
PLAINT="/api/Challenges/?key=errorHandlingChallenge"
NULLK="/api/Challenges/?key=NoSuchChallengeKey554"
def get(path,label):
    req=urllib.request.Request(BASE+path,method="GET",headers={"User-Agent":"agent554-bounded"})
    try:
        with urllib.request.urlopen(req,timeout=15) as r:
            body=r.read(); status=r.status; ct=r.headers.get("Content-Type","")
    except urllib.error.HTTPError as e:
        body=e.read(); status=e.code; ct=e.headers.get("Content-Type","") if e.headers else ""
    try:
        j=json.loads(body); data=j.get("data",j) if isinstance(j,dict) else j
        ids=[d.get("id") for d in data] if isinstance(data,list) else []
        n=len(data) if isinstance(data,list) else -1
    except Exception:
        ids=[]; n=-1
    return {"label":label,"path":path,"status":status,"ct":ct,"bytes":len(body),"sha256":hashlib.sha256(body).hexdigest(),"n":n,"ids":ids}
probes=[("P0_baseline","/api/Challenges/"),("P1_plain_key27",PLAINT),("P2_pctenc65",ENC65),("P2b_pctenc65_repro",ENC65),("P3_null",NULLK)]
res=[get(p,l) for l,p in probes]
lines=[f"agent_554 pctenc differential ts={ts} base={BASE}",
 "predeclared: M1_decode=>P2 n=1[27] 570B sha ad98e4ff==P1; M2_nodecode=>P2 n=0 30B sha 20bc1392; M3_ignore/error=>n=116 or status!=200",
 "anchors552/553: P1 ad98e4fffb2b/570/n1[27] P0 67662/n116 sha3ef22a07 null 20bc1392/30/n0"]
lines+=[json.dumps(r) for r in res]
p0,p1,p2,p2b,p3=res
checks={"P1_matches552_anchor": p1["sha256"].startswith("ad98e4fffb2b") and p1["n"]==1 and p1["bytes"]==570,
 "P2_repro_stable": p2["sha256"]==p2b["sha256"] and p2["status"]==p2b["status"],
 "M1_decode": p2["n"]==1 and p2["ids"]==[27] and p2["bytes"]==570 and p2["sha256"]==p1["sha256"],
 "M2_nodecode": p2["n"]==0 and p2["bytes"]==30,
 "M3_ignore_or_error": p2["n"]==116 or p2["status"]!=200,
 "P3_null_empty": p3["n"]==0 and p3["bytes"]==30,
 "status_constant_200": all(r["status"]==200 for r in res)}
lines.append("CHECKS "+json.dumps(checks))
if checks["M1_decode"]: verdict="M1_decode_survives"
elif checks["M2_nodecode"]: verdict="M2_nodecode_survives"
elif checks["M3_ignore_or_error"]: verdict="M3_survives"
else: verdict="none_of_models"
lines.append("VERDICT "+verdict)
out=os.environ.get("AG554_OUT","")
txt="\n".join(lines)+"\n"
open(out,"w").write(txt) if out else print(txt)
print(txt); print("OUT="+out)
