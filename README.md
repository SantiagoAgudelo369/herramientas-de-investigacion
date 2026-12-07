# Herramientas de investigación

Scripts que uso para investigar sin depender de APIs de pago: buscar y transcribir videos de YouTube en cualquier
idioma, buscar repositorios en GitHub y posts en Reddit, y seguir el dinero en billeteras de Solana.

*English: research scripts that need no paid APIs: YouTube search with transcripts in any language (subtitles first,
faster-whisper on the GPU as fallback), GitHub and Reddit search, and Solana wallet tracing with the public RPC.*

## Instalación

Python 3.10 o más nuevo.

```bash
git clone https://github.com/SantiagoAgudelo369/herramientas-de-investigacion
cd herramientas-de-investigacion
pip install -r requirements.txt
pip install faster-whisper        # solo si vas a transcribir audio
```

## investigar.py

```bash
python investigar.py yt "copy trading solana" --n 8 --lang es,en,pt --transcribir
python investigar.py gh "whatsapp desktop automation" --n 10
python investigar.py reddit "faster-whisper windows cublas" --n 10
```

- `yt` busca con yt-dlp y trae la transcripción: primero los subtítulos (también los automáticos, de cualquier
  idioma, con youtube-transcript-api); si no hay, baja el audio y lo transcribe con faster-whisper en la GPU.
- Si YouTube bloquea la descarga con el cliente por defecto, prueba solo los clientes `tv`, `web_safari`,
  `android_vr` y `mweb`.
- `--max 0` trae la transcripción completa (por defecto se recorta a 6.000 caracteres).
- `WHISPER_PYTHON` apunta al intérprete que tiene faster-whisper, si no es el mismo que corre el script.

## whisper_gpu.py

Transcribe un audio con faster-whisper en la GPU. En Windows resuelve el error `cublas64_12.dll is not found`:
antes de cargar el modelo agrega al buscador de DLL las carpetas `bin` de las ruedas `nvidia-cublas-cu12` y
`nvidia-cudnn-cu12` instaladas por pip.

```bash
python whisper_gpu.py audio.m4a
```

## onchain/

Rastreo de billeteras de Solana con el nodo público, sin clave. Ver [onchain/README.md](onchain/README.md).

## Licencia

MIT (archivo LICENSE).
