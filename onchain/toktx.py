# -*- coding: utf-8 -*-
"""Para firmas dadas (prefijos), muestra transferencias de tokens y SOL con origen/destino (dueños)."""
import sys, json, httpx, datetime, time
sys.stdout.reconfigure(encoding="utf-8")
RPC = "https://api.mainnet-beta.solana.com"
W = sys.argv[1]; prefijos = sys.argv[2:]
sigs = json.load(open("sigs_%s.json" % W[:6]))
full = [s["signature"] for s in sigs if any(s["signature"].startswith(p) for p in prefijos)]
def gtx(s):
    for i in range(8):
        j = httpx.post(RPC, json={"jsonrpc": "2.0", "id": 1, "method": "getTransaction", "params": [s, {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 0}]}, timeout=60).json()
        if j.get("result"): return j["result"]
        time.sleep(2 + 2 * i)
for s in full:
    tx = gtx(s)
    bt = datetime.datetime.utcfromtimestamp(tx["blockTime"]).strftime("%Y-%m-%d %H:%M:%S")
    # mapa cuenta-token -> dueño y mint
    own = {}
    keys = [k["pubkey"] for k in tx["transaction"]["message"]["accountKeys"]]
    for b in (tx["meta"].get("preTokenBalances") or []) + (tx["meta"].get("postTokenBalances") or []):
        own[keys[b["accountIndex"]]] = (b.get("owner"), b["mint"])
    signer = keys[0]
    print("==", bt, s, "| firmante:", signer)
    ins = tx["transaction"]["message"]["instructions"] + [x for g in (tx["meta"].get("innerInstructions") or []) for x in g["instructions"]]
    progs = set()
    for x in ins:
        progs.add(x.get("programId", "")[:10])
        p = x.get("parsed")
        if isinstance(p, dict) and p.get("type") in ("transfer", "transferChecked"):
            inf = p["info"]
            if x.get("program") == "system":
                print("   SOL", inf["source"], "->", inf["destination"], inf["lamports"] / 1e9)
            else:
                src, dst = inf.get("source"), inf.get("destination")
                amt = inf.get("amount") or (inf.get("tokenAmount") or {}).get("uiAmountString")
                so, dn = own.get(src, (inf.get("authority"), inf.get("mint"))), own.get(dst, ("?", inf.get("mint")))
                print("   TOKEN", (so[1] or inf.get("mint") or "?")[:10], "de dueño", so[0], "a dueño", dn[0], "cant(raw/ui)", amt)
    print("   programas:", sorted(progs))
    logs = tx["meta"].get("logMessages") or []
    memo = [l for l in logs if "Memo" in l or "memo" in l]
    if memo: print("   memo:", memo[:2])
    time.sleep(0.5)
