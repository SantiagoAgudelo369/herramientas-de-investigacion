# -*- coding: utf-8 -*-
"""investigar.py: investigar en YouTube, GitHub y Reddit desde la consola, sin API keys.
  yt "consulta" [--n 8] [--lang es,en,pt] [--transcribir]  busca videos en YouTube y trae la
       transcripcion (subtitulos de cualquier idioma; si no hay, audio + faster-whisper GPU).
  gh "consulta" [--n 10]        busca repos en GitHub (API publica, sin token).
  reddit "consulta" [--n 10]    busca posts en Reddit (JSON publico).
Salida en texto plano. Sin costo, sin API keys."""
import sys, json, subprocess, argparse, os, tempfile, urllib.parse, shutil
import httpx

# 02-sep-2026: sin esto, un titulo con emoji tumbaba el modo yt en Windows (cp1252).
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/128 Safari/537.36"}
AQUI = os.path.dirname(os.path.abspath(__file__))


def yt(q, n, langs, transcribir, maximo=6000):
    import yt_dlp
    with yt_dlp.YoutubeDL({"quiet": True, "extract_flat": True, "skip_download": True}) as y:
        info = y.extract_info("ytsearch%d:%s" % (n, q), download=False)
    vids = info.get("entries") or []
    for v in vids:
        print("- %s | %s | %s | https://youtu.be/%s" % (v.get("title"), v.get("uploader") or v.get("channel"), v.get("duration_string") or v.get("duration"), v["id"]))
    if not transcribir:
        return
    from youtube_transcript_api import YouTubeTranscriptApi
    for v in vids:
        print("\n=== %s (%s)" % (v.get("title"), v["id"]))
        try:
            tr = YouTubeTranscriptApi().fetch(v["id"], languages=langs)
            texto = " ".join(s.text for s in tr)
            print(texto[:maximo] if maximo else texto)
            continue
        except Exception as e:
            print("(sin subtitulos: %s) -> faster-whisper" % type(e).__name__)
        try:
            tmp = tempfile.mkdtemp(); out = os.path.join(tmp, "a.%(ext)s")
            # 26-sep-2026: con la IP marcada por YouTube (subtitulos en IpBlocked/429) el cliente por
            # defecto tambien puede dar 403 al bajar el audio; se prueban otros clientes en orden.
            for clientes in (None, ["tv"], ["web_safari"], ["android_vr"], ["mweb"]):
                opts = {"quiet": True, "noprogress": True, "no_warnings": True, "format": "bestaudio/best", "outtmpl": out, "retries": 3}
                if clientes:
                    opts["extractor_args"] = {"youtube": {"player_client": clientes}}
                try:
                    with yt_dlp.YoutubeDL(opts) as y:
                        y.download(["https://youtu.be/" + v["id"]])
                except Exception:
                    pass
                if os.listdir(tmp):
                    break
            f = [os.path.join(tmp, x) for x in os.listdir(tmp)][0]
            # 26-sep-2026: "python3.11" a secas daba WinError 2 desde el venv y, ya encontrado, faltaba
            # cublas64_12.dll. El ayudante whisper_gpu.py carga las DLL de las ruedas nvidia.
            # 10-oct-2026: `uv python install 3.11` dejó un lanzador roto en ~/.local/bin que el
            # which encontraba primero. Va primero el python3.11 de la Store, que es el que tiene
            # faster-whisper y las ruedas nvidia; el which queda de respaldo.
            # WHISPER_PYTHON apunta al intérprete que tiene faster-whisper; si no se define, el mismo que corre esto.
            py311 = os.environ.get("WHISPER_PYTHON") or sys.executable
            r = subprocess.run([py311, os.path.join(AQUI, "whisper_gpu.py"), f], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1800)
            salida = r.stdout or r.stderr[-500:]
            print(salida[:maximo] if maximo else salida)
        except Exception as e:
            print("(no se pudo transcribir: %s)" % e)


def gh(q, n):
    r = httpx.get("https://api.github.com/search/repositories", params={"q": q, "sort": "stars", "per_page": n},
                  headers={**UA, "Accept": "application/vnd.github+json"}, timeout=40)
    d = r.json()
    if "items" not in d:
        # sin token la API deja 10 consultas por minuto; pasado eso responde 403 sin items
        print("github: %s (limite de 10 consultas por minuto sin token; esperar 60 s)" % str(d.get("message") or r.status_code)[:120])
        return
    if not d["items"]:
        print("github: 0 repos para esa consulta (probar con menos palabras)")
    for it in d["items"]:
        print("- %s | estrellas %s | %s | %s" % (it["full_name"], it["stargazers_count"], (it.get("description") or "")[:110], it["html_url"]))


def _reddit_ddg(q, n):
    """Descubre hilos de Reddit con el buscador HTML de DuckDuckGo. Devuelve [(url, titulo)].
    DDG responde 202 (reto anti-bot) si se le pega seguido: se reintenta con pausa."""
    import re, html, time
    for intento in range(3):
        r = httpx.get("https://html.duckduckgo.com/html/", params={"q": "site:reddit.com " + q}, headers=UA, timeout=40, follow_redirects=True)
        if r.status_code == 200:
            break
        time.sleep(4 * (intento + 1))
    hilos = []
    for m in re.finditer(r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>', r.text, re.S):
        href, titulo = m.group(1), re.sub("<.*?>", "", m.group(2))
        if "uddg=" in href:
            href = urllib.parse.unquote(urllib.parse.parse_qs(urllib.parse.urlparse(href).query).get("uddg", [href])[0])
        if "reddit.com" in href and "/comments/" in href:
            hilos.append((href.split("?")[0], html.unescape(titulo)))
    if hilos:
        return hilos[:n]
    # 06-sep-2026: cuando DuckDuckGo se agota (202 seguidos), Brave Search en HTML sigue
    # entregando los enlaces a hilos (24 en la prueba). Sin titulo: se usa el slug del hilo.
    r = httpx.get("https://search.brave.com/search", params={"q": "site:reddit.com " + q, "source": "web"}, headers=UA, timeout=40, follow_redirects=True)
    for u in dict.fromkeys(x.split("?")[0] for x in re.findall(r'href="(https://www\.reddit\.com/r/[^"]+/comments/[^"]+)"', r.text)):
        hilos.append((u, u.rstrip("/").split("/")[-1].replace("_", " ")))
    return hilos[:n]


def _reddit_wayback(url):
    """Lee un hilo por su copia en Wayback (archive.org no bloquea) y devuelve los parrafos
    (cuerpo del post y comentarios). None si no hay copia."""
    import re, html
    for u in (url, url.replace("www.reddit.com", "old.reddit.com")):
        r = httpx.get("https://archive.org/wayback/available", params={"url": u}, headers=UA, timeout=40)
        try:
            snap = r.json()["archived_snapshots"]["closest"]["url"]
        except Exception:
            continue
        r = httpx.get(snap, headers=UA, timeout=60, follow_redirects=True)
        vistos = []
        for p in re.findall(r"<p[^>]*>(.*?)</p>", r.text, re.S):
            t = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", p))).strip()
            if len(t) > 35 and "first-child" not in t and t not in vistos:
                vistos.append(t)
        return snap, vistos
    return None, []


def reddit(q, n):
    r = httpx.get("https://www.reddit.com/search.json", params={"q": q, "limit": n, "sort": "relevance"}, headers=UA, timeout=40, follow_redirects=True)
    if r.status_code == 200:
        for c in r.json().get("data", {}).get("children", []):
            d = c["data"]
            print("- r/%s | %s | votos %s | comentarios %s | https://reddit.com%s\n    %s" % (
                d.get("subreddit"), d.get("title"), d.get("score"), d.get("num_comments"), d.get("permalink"), (d.get("selftext") or "")[:220].replace("\n", " ")))
        return
    # 06-sep-2026: el JSON publico da 403, old.reddit exige login, el Reddit nuevo bloquea el
    # Chromium headless ("blocked by network security") y PullPush.io cerro para agentes (429).
    # La via que responde (sesiones del 10-jun en el vault): DuckDuckGo HTML descubre los hilos
    # y Wayback entrega el contenido. Sin snapshot, el hilo queda solo con titulo y enlace.
    print("reddit JSON HTTP %s; descubriendo hilos por DuckDuckGo y leyendo por Wayback" % r.status_code)
    hilos = _reddit_ddg(q, n)
    if not hilos:
        print("duckduckgo no devolvio hilos (reto anti-bot o consulta sin resultados); probar en un minuto o con otras palabras")
        return
    for url, titulo in hilos:
        print("\n### %s\n%s" % (titulo, url))
        snap, parrafos = _reddit_wayback(url)
        if not snap:
            print("   (sin copia en Wayback)")
            continue
        print("   copia: %s · %d parrafos" % (snap, len(parrafos)))
        for t in parrafos[:12]:
            print("   · " + t[:300])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("modo"); ap.add_argument("consulta"); ap.add_argument("--n", type=int, default=8)
    ap.add_argument("--lang", default="es,en,pt"); ap.add_argument("--transcribir", action="store_true")
    # 27-sep-2026: el recorte fijo de 6.000 caracteres dejaba sin el final a los videos largos
    ap.add_argument("--max", type=int, default=6000, help="caracteres por transcripción; 0 = completa")
    a = ap.parse_args()
    if a.modo == "yt":
        yt(a.consulta, a.n, a.lang.split(","), a.transcribir, a.max)
    elif a.modo == "gh":
        gh(a.consulta, a.n)
    elif a.modo == "reddit":
        reddit(a.consulta, a.n)
    else:
        raise SystemExit("modo: yt | gh | reddit")
