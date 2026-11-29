# onchain: rastrear billeteras de Solana sin API key

Scripts para seguir el dinero en Solana con el nodo público (`api.mainnet-beta.solana.com`, sin clave). Sirvieron para
encontrar la billetera real de un trader partiendo de la única dirección que él había publicado.

Solo necesitan `httpx`. Se corren desde una carpeta de trabajo: guardan `sigs_<6 letras>.json` en la carpeta actual.

| script | uso | qué hace |
|---|---|---|
| `rpc.py` | `rpc.py <billetera>` | saldo de SOL, firmas por mes (hasta 5.000) y tokens con saldo |
| `allsigs.py` | `allsigs.py <billetera> [paginas]` | historial completo de firmas, primera y última fecha, conteo por mes |
| `scan.py` | `scan.py <billetera> <desde> <hasta> [mint]` | por transacción: cambio de SOL y de cada token, y transferencias de 1 SOL o más con su contraparte. Con `mint` solo imprime las que tocan ese token o mueven 5 SOL o más; con `""` imprime todo |
| `follow.py` | `follow.py <billetera> [n] [ultimas]` | sigue el dinero: transferencias de 0,5 SOL o más en las últimas n transacciones |
| `toktx.py` | `toktx.py <billetera> <prefijo_firma>...` | decodifica transacciones puntuales: firmante, transferencias de SOL y de tokens con dueño de origen y destino, programas |
| `fwd.py` | `fwd.py <direccion>...` | adónde reenvía una dirección y qué tan "caliente" es el destino (1.000 firmas en pocos minutos suele ser un pool o un exchange) |
| `ledger2.py` | `ledger2.py <billetera>` | libro contable completo (cambio de SOL, USDC y USDT por transacción), 6 hilos sobre 3 nodos públicos; unas 30 transacciones por minuto |

## Trampas que ya costaron tiempo

- **Las transacciones fallidas también muestran instrucciones de transferencia.** Revisar el campo `err` de la firma
  antes de contar plata: ocho "envíos de 300 SOL" resultaron ser intentos fallidos de compra (error 6001). Solo se
  cobra la comisión.
- **Una transferencia de SOL a una cuenta propia de wSOL es envolver SOL para un intercambio.** Mirar el cambio de
  tokens en la misma transacción antes de llamarla envío a un tercero.
- Las billeteras con plata visible reciben polvo y **envenenamiento de direcciones**: direcciones parecidas a las
  contrapartes reales (`J7JhQq…` imitando a `J7JhWv…`). La mayoría de sus transacciones son de terceros: filtrar por
  firmante.
- El nodo público limita fuerte a `getTransaction`: sirve para rangos de fechas puntuales. Un historial de miles de
  transacciones tarda horas.
- Precio histórico de SOL: `https://api.binance.com/api/v3/klines?symbol=SOLUSDT&interval=1d&startTime=<ms>&limit=1`.
  Precio actual de tokens: `https://api.dexscreener.com/tokens/v1/solana/<mints separados por coma>`.
