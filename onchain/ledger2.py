# -*- coding: utf-8 -*-
"""Libro contable de la boveda en paralelo (3 hilos, reanudable). Mismo formato que ledger.py."""
import sys, json, httpx, time, os, threading
from concurrent.futures import ThreadPoolExecutor
sys.stdout.reconfigure(encoding="utf-8")
RPCS = ["https://api.mainnet-beta.solana.com", "https://api.mainnet.solana.com", "https://solana-mainnet.gateway.tatum.io"]
W = sys.argv[1]
OUT = "ledger_%s.jsonl" % W[:6]
USDC, USDT = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v", "Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB"
sigs = json.load(open("sigs_%s.json" % W[:6]))
hechas = set()
if os.path.exists(OUT):
    for l in open(OUT, encoding="utf-8"):
        try: hechas.add(json.loads(l)["sig"])
        except Exception: pass
pend = [s for s in sigs if s["signature"] not in hechas and not s.get("err")]
print("pendientes:", len(pend), flush=True)
lock = threading.Lock()
fh = open(OUT, "a", encoding="utf-8")
cli = httpx.Client(timeout=60)
import itertools
_rr = itertools.count()
def uno(s):
    tx = None
    for i in range(12):
        try:
            j = cli.post(RPCS[(next(_rr) + i) % len(RPCS)], json={"jsonrpc": "2.0", "id": 1, "method": "getTransaction", "params": [s["signature"], {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 0}]}).json()
            if j.get("result"): tx = j["result"]; break
        except Exception:
            pass
        time.sleep(1.5 * (i + 1))
    if not tx: return
    keys = [k["pubkey"] for k in tx["transaction"]["message"]["accountKeys"]]
    i = keys.index(W) if W in keys else None
    dsol = (tx["meta"]["postBalances"][i] - tx["meta"]["preBalances"][i]) / 1e9 if i is not None else 0
    def tok(m, lado):
        return sum(float(b["uiTokenAmount"]["uiAmount"] or 0) for b in (tx["meta"].get(lado) or []) if b.get("owner") == W and b["mint"] == m)
    rec = {"sig": s["signature"], "t": tx["blockTime"], "firmante": keys[0], "dsol": dsol,
           "dusdc": tok(USDC, "postTokenBalances") - tok(USDC, "preTokenBalances"),
           "dusdt": tok(USDT, "postTokenBalances") - tok(USDT, "preTokenBalances")}
    with lock:
        fh.write(json.dumps(rec) + "\n"); fh.flush()
with ThreadPoolExecutor(max_workers=6) as ex:
    list(ex.map(uno, pend))
print("listo", flush=True)
