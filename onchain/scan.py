# -*- coding: utf-8 -*-
"""Escanea transacciones de una billetera en un rango de fechas: delta de SOL y de cada token (owner = billetera)."""
import sys, json, httpx, datetime, time
sys.stdout.reconfigure(encoding="utf-8")
RPC = "https://api.mainnet-beta.solana.com"
W, desde, hasta = sys.argv[1], sys.argv[2], sys.argv[3]
MINT = sys.argv[4] if len(sys.argv) > 4 else None
sigs = json.load(open("sigs_%s.json" % W[:6]))
f = lambda t: datetime.datetime.utcfromtimestamp(t).strftime("%Y-%m-%d %H:%M:%S") if t else "?"
sel = [s for s in sigs if s.get("blockTime") and desde <= f(s["blockTime"])[:10] <= hasta]
sel.reverse()
print("tx en rango:", len(sel))
def gtx(s):
    for i in range(8):
        j = httpx.post(RPC, json={"jsonrpc": "2.0", "id": 1, "method": "getTransaction", "params": [s, {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 0}]}, timeout=60).json()
        if j.get("result"): return j["result"]
        time.sleep(2 + 2 * i)
tot = {}
for s in sel:
    tx = gtx(s["signature"])
    if not tx: print("?", s["signature"][:16]); continue
    keys = [k["pubkey"] for k in tx["transaction"]["message"]["accountKeys"]]
    i = keys.index(W) if W in keys else None
    dsol = (tx["meta"]["postBalances"][i] - tx["meta"]["preBalances"][i]) / 1e9 if i is not None else 0
    pre = {(b["mint"]): float(b["uiTokenAmount"]["uiAmount"] or 0) for b in (tx["meta"].get("preTokenBalances") or []) if b.get("owner") == W}
    post = {(b["mint"]): float(b["uiTokenAmount"]["uiAmount"] or 0) for b in (tx["meta"].get("postTokenBalances") or []) if b.get("owner") == W}
    dtok = {m: post.get(m, 0) - pre.get(m, 0) for m in set(pre) | set(post) if abs(post.get(m, 0) - pre.get(m, 0)) > 0}
    # transferencias de SOL grandes con contraparte
    cp = []
    ins = tx["transaction"]["message"]["instructions"] + [x for g in (tx["meta"].get("innerInstructions") or []) for x in g["instructions"]]
    for x in ins:
        p = x.get("parsed")
        if isinstance(p, dict) and x.get("program") == "system" and p.get("type") == "transfer":
            inf = p["info"]
            if W in (inf.get("source"), inf.get("destination")) and inf.get("lamports", 0) >= 1e9:
                cp.append("%s>%s %.1f" % (inf["source"], inf["destination"], inf["lamports"] / 1e9))
    if MINT and MINT not in dtok and not cp and abs(dsol) < 5:
        continue
    for m, d in dtok.items(): tot[m] = tot.get(m, 0) + d
    tokstr = ", ".join("%s:%+.4g" % (m[:6], d) for m, d in dtok.items())
    print(f(tx["blockTime"]), "| SOL %+.3f" % dsol, "|", tokstr, "|", "; ".join(cp), "|", s["signature"][:14])
    time.sleep(0.3)
print("TOTAL token deltas en rango:", {k[:8]: round(v, 4) for k, v in tot.items()})
