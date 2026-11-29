# -*- coding: utf-8 -*-
"""Sigue el dinero: transferencias de SOL entrantes/salientes grandes de una billetera (jsonParsed)."""
import sys, json, httpx, datetime, time
sys.stdout.reconfigure(encoding="utf-8")
RPC = "https://api.mainnet-beta.solana.com"
W = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 60; MODO = sys.argv[3] if len(sys.argv) > 3 else "ultimas"
sigs = json.load(open("sigs_%s.json" % W[:6]))
lista = sigs[:N] if MODO == "ultimas" else sigs[-N:]
def gtx(s):
    for i in range(6):
        r = httpx.post(RPC, json={"jsonrpc": "2.0", "id": 1, "method": "getTransaction", "params": [s, {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 0}]}, timeout=60)
        j = r.json()
        if "result" in j: return j["result"]
        time.sleep(2 + 2 * i)
    return None
for s in lista:
    tx = gtx(s["signature"])
    if not tx: print("?", s["signature"][:20]); continue
    bt = datetime.datetime.utcfromtimestamp(tx["blockTime"]).strftime("%Y-%m-%d %H:%M")
    keys = [k["pubkey"] if isinstance(k, dict) else k for k in tx["transaction"]["message"]["accountKeys"]]
    pre, post = tx["meta"]["preBalances"], tx["meta"]["postBalances"]
    idx = keys.index(W) if W in keys else None
    delta = (post[idx] - pre[idx]) / 1e9 if idx is not None else None
    transf = []
    ins = tx["transaction"]["message"]["instructions"] + [i for g in (tx["meta"].get("innerInstructions") or []) for i in g["instructions"]]
    for ins_ in ins:
        p = ins_.get("parsed")
        if isinstance(p, dict) and p.get("type") in ("transfer", "transferChecked") and ins_.get("program") == "system":
            inf = p["info"]
            if W in (inf.get("source"), inf.get("destination")) and inf.get("lamports", 0) >= 0.5e9:
                transf.append("%s -> %s : %.2f SOL" % (inf["source"][:8], inf["destination"], inf["lamports"] / 1e9))
    progs = sorted(set(k[:6] for k in keys if k.endswith("11111111") is False))[:0]
    print(bt, "| delta SOL %+.3f" % delta if delta is not None else "", "|", "; ".join(transf) if transf else "", "|", s["signature"][:16])
    time.sleep(0.4)
