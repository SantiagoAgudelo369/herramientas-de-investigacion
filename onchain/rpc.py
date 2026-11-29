# -*- coding: utf-8 -*-
import sys, json, httpx, datetime
sys.stdout.reconfigure(encoding="utf-8")
RPC = "https://api.mainnet-beta.solana.com"
W = sys.argv[1]
def call(m, p):
    r = httpx.post(RPC, json={"jsonrpc": "2.0", "id": 1, "method": m, "params": p}, timeout=60)
    return r.json()
b = call("getBalance", [W])
print("SOL balance:", (b.get("result") or {}).get("value", 0) / 1e9)
# firmas (paginado hasta 5000)
sigs, before = [], None
for _ in range(5):
    p = {"limit": 1000}
    if before: p["before"] = before
    r = call("getSignaturesForAddress", [W, p]).get("result") or []
    if not r: break
    sigs += r; before = r[-1]["signature"]
    if len(r) < 1000: break
print("firmas leidas:", len(sigs))
if sigs:
    f = lambda t: datetime.datetime.utcfromtimestamp(t).strftime("%Y-%m-%d %H:%M") if t else None
    print("ultima tx:", f(sigs[0].get("blockTime")), sigs[0]["signature"])
    print("mas vieja leida:", f(sigs[-1].get("blockTime")), sigs[-1]["signature"])
    # actividad por mes
    from collections import Counter
    c = Counter(f(s.get("blockTime"))[:7] for s in sigs if s.get("blockTime"))
    for k in sorted(c): print("  ", k, c[k])
    json.dump(sigs, open("sigs_%s.json" % W[:6], "w"), indent=0)
# tokens en poder
for prog in ("TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA", "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"):
    t = call("getTokenAccountsByOwner", [W, {"programId": prog}, {"encoding": "jsonParsed"}])
    accs = (t.get("result") or {}).get("value") or []
    con_saldo = []
    for a in accs:
        info = a["account"]["data"]["parsed"]["info"]
        amt = info["tokenAmount"]
        if float(amt.get("uiAmount") or 0) > 0:
            con_saldo.append((info["mint"], amt.get("uiAmountString")))
    print(prog[:6], "cuentas token:", len(accs), "con saldo:", len(con_saldo))
    for m, a in con_saldo[:60]: print("   ", m, a)
