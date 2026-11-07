"""
Entrada da API na Vercel (FastAPI serverless) — demonstração online do ZelaCidade.

Na Vercel o sistema de arquivos do projeto é somente leitura; por isso o banco de
demonstração (data/zelacidade_demo.db) é copiado para /tmp a cada instância nova.
Os dados gravados online são temporários (somem quando a instância é reciclada).
O front-end React já compilado fica em public/ e é servido pela CDN da Vercel.
Localmente use:  uvicorn src.backend.app:app --port 8000
"""
import os
import shutil
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
if os.environ.get("VERCEL"):
    destino = Path("/tmp/zelacidade.db")
    if not destino.exists():
        shutil.copy(RAIZ / "data" / "zelacidade_demo.db", destino)
    os.environ.setdefault("ZELA_DB", str(destino))
    os.environ.setdefault("ZELA_UPLOADS", "/tmp/uploads")

from fastapi.staticfiles import StaticFiles  # noqa: E402

from src.backend.app import app  # noqa: E402

# Se a CDN não atender a rota, a própria função entrega o front-end (rotas /api têm prioridade)
if (RAIZ / "public" / "index.html").exists():
    app.mount("/", StaticFiles(directory=RAIZ / "public", html=True), name="front")
