# -*- coding: utf-8 -*-
import sys, json, httpx, datetime, time
from collections import Counter
sys.stdout.reconfigure(encoding="utf-8")
RPC = "https://api.mainnet-beta.solana.com"
W = sys.argv[1]; MAXP = int(sys.argv[2]) if len(sys.argv) > 2 else 40
sigs, before = [], None
for _ in range(MAXP):
    p = {"limit": 1000}
    if before: p["before"] = before
    for i in range(6):
        j = httpx.post(RPC, json={"jsonrpc": "2.0", "id": 1, "method": "getSignaturesForAddress", "params": [W, p]}, timeout=60).json()
        if "result" in j: break
        time.sleep(3 + 3 * i)
    r = j.get("result") or []
    if not r: break
    sigs += r; before = r[-1]["signature"]
    if len(r) < 1000: break
f = lambda t: datetime.datetime.utcfromtimestamp(t).strftime("%Y-%m-%d %H:%M") if t else "?"
print(W, "firmas:", len(sigs), "| completo" if len(sigs) % 1000 != 0 else "| (puede haber mas)")
print("primera:", f(sigs[-1].get("blockTime")), sigs[-1]["signature"])
print("ultima:", f(sigs[0].get("blockTime")), sigs[0]["signature"])
c = Counter(f(s.get("blockTime"))[:7] for s in sigs)
print(" ".join("%s:%d" % (k, c[k]) for k in sorted(c)))
json.dump(sigs, open("sigs_%s.json" % W[:6], "w"))
