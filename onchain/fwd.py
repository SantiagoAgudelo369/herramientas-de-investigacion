# -*- coding: utf-8 -*-
"""Adonde reenvia una direccion (SOL y tokens) y que tan 'caliente' es el destino (firmas por minuto)."""
import sys, json, httpx, datetime, time
from collections import defaultdict
sys.stdout.reconfigure(encoding="utf-8")
RPC = "https://api.mainnet-beta.solana.com"
def rpc(m, p):
    for i in range(8):
        j = httpx.post(RPC, json={"jsonrpc": "2.0", "id": 1, "method": m, "params": p}, timeout=60).json()
        if "result" in j: return j["result"]
        time.sleep(2 + 2 * i)
for W in sys.argv[1:]:
    sigs = json.load(open("sigs_%s.json" % W[:6]))
    dest = defaultdict(float); dest_tok = defaultdict(float)
    for s in sigs:
        tx = rpc("getTransaction", [s["signature"], {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 0}])
        if not tx: continue
        keys = [k["pubkey"] for k in tx["transaction"]["message"]["accountKeys"]]
        own = {}
        for b in (tx["meta"].get("preTokenBalances") or []) + (tx["meta"].get("postTokenBalances") or []):
            own[keys[b["accountIndex"]]] = (b.get("owner"), b["mint"])
        for x in tx["transaction"]["message"]["instructions"] + [y for g in (tx["meta"].get("innerInstructions") or []) for y in g["instructions"]]:
            p = x.get("parsed")
            if not isinstance(p, dict) or p.get("type") not in ("transfer", "transferChecked"): continue
            inf = p["info"]
            if x.get("program") == "system" and inf.get("source") == W:
                dest[inf["destination"]] += inf["lamports"] / 1e9
            elif x.get("program") in ("spl-token", "spl-token-2022"):
                so = own.get(inf.get("source"), (inf.get("authority"), None))
                dn = own.get(inf.get("destination"), ("?", None))
                if so[0] == W or inf.get("authority") == W:
                    amt = float((inf.get("tokenAmount") or {}).get("uiAmount") or 0) or float(inf.get("amount") or 0) / 1e6
                    dest_tok[(dn[0], (so[1] or dn[1] or "?")[:6])] += amt
        time.sleep(0.25)
    print("=====", W, "| tx:", len(sigs))
    for d, v in sorted(dest.items(), key=lambda z: -z[1])[:5]:
        r = rpc("getSignaturesForAddress", [d, {"limit": 1000}]) or []
        span = (r[0]["blockTime"] - r[-1]["blockTime"]) / 60 if len(r) > 1 and r[0].get("blockTime") and r[-1].get("blockTime") else None
        print("  SOL ->", d, "%.2f SOL" % v, "| destino: %d firmas recientes en %s min" % (len(r), round(span, 1) if span is not None else "?"))
    for (d, m), v in sorted(dest_tok.items(), key=lambda z: -z[1])[:5]:
        r = rpc("getSignaturesForAddress", [d, {"limit": 1000}]) or [] if d and d != "?" else []
        span = (r[0]["blockTime"] - r[-1]["blockTime"]) / 60 if len(r) > 1 and r[0].get("blockTime") and r[-1].get("blockTime") else None
        print("  TOKEN", m, "->", d, "%.2f" % v, "| destino: %d firmas recientes en %s min" % (len(r), round(span, 1) if span is not None else "?"))
