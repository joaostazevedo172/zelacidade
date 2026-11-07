"""Persistência em SQLite (arquivo único, sem servidor — adequado à POC)."""
from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = Path(os.getenv("ZELA_DB", ROOT / "data" / "zelacidade.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS solicitacoes (
    protocolo TEXT PRIMARY KEY,
    criado_em TEXT NOT NULL,
    atualizado_em TEXT NOT NULL,
    texto_publico TEXT NOT NULL,          -- já com PII mascarada
    pii_detectada TEXT,                   -- tipos removidos (ex.: ["CPF"])
    categoria TEXT NOT NULL,
    confianca REAL,
    urgencia REAL,
    lat REAL, lng REAL, bairro TEXT,
    orgao TEXT, prioridade_escore REAL, prioridade_nivel TEXT, sla_horas INTEGER, prazo TEXT,
    componentes TEXT,
    status TEXT NOT NULL DEFAULT 'RECEBIDA',
    origem TEXT NOT NULL DEFAULT 'cidadao',     -- cidadao | sensor_iot
    grupo_id TEXT,                              -- agrupamento de duplicados
    imagem_path TEXT, visao TEXT,
    contato_hash TEXT, contato_cifrado TEXT, contato_expira_em TEXT,
    resposta TEXT
);
CREATE TABLE IF NOT EXISTS auditoria (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL, protocolo TEXT, acao TEXT NOT NULL, ator TEXT NOT NULL, detalhe TEXT
);
CREATE TABLE IF NOT EXISTS leituras_sensor (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sensor_id TEXT, ts TEXT, nivel_cm REAL, chuva_mm_h REAL, temperatura_c REAL,
    lat REAL, lng REAL, bairro TEXT,
    anomalia_score REAL, spike INTEGER, alerta INTEGER
);
"""


def agora() -> str:
    return datetime.now().isoformat(timespec="seconds")


@contextmanager
def conexao():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    try:
        yield con
        con.commit()
    finally:
        con.close()


def iniciar():
    with conexao() as c:
        c.executescript(SCHEMA)


def auditar(con, protocolo: str | None, acao: str, ator: str, detalhe: dict | None = None):
    con.execute("INSERT INTO auditoria (ts, protocolo, acao, ator, detalhe) VALUES (?,?,?,?,?)",
                (agora(), protocolo, acao, ator, json.dumps(detalhe or {}, ensure_ascii=False)))


def linha_para_dict(r: sqlite3.Row) -> dict:
    d = dict(r)
    for k in ("componentes", "visao", "pii_detectada"):
        if d.get(k):
            d[k] = json.loads(d[k])
    # nunca expor dados de contato pela API
    for k in ("contato_hash", "contato_cifrado"):
        d.pop(k, None)
    return d
