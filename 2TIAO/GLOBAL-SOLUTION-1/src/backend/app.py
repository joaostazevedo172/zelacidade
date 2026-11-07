"""
API REST do ZelaCidade (FastAPI).

Executar:  uvicorn src.backend.app:app --reload --port 8000
Docs interativas (Swagger): http://localhost:8000/docs
"""
from __future__ import annotations

import json
import math
import os
import random
import string
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sklearn.metrics.pairwise import cosine_similarity

from . import auth, clima, db, governanca, priorizacao, resposta, visao
from .nlp import CATEGORIAS_LEGIVEIS, ClassificadorNLP

ROOT = Path(__file__).resolve().parents[2]
UPLOADS = Path(os.getenv("ZELA_UPLOADS", ROOT / "data" / "uploads"))
STATUS_VALIDOS = ["RECEBIDA", "ENCAMINHADA", "EM_EXECUCAO", "CONCLUIDA", "ESCALADA"]

app = FastAPI(title="ZelaCidade API", version="1.0",
              description="Triagem inteligente de solicitações de zeladoria urbana — POC Global Solution FIAP")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

db.iniciar()
UPLOADS.mkdir(parents=True, exist_ok=True)
NLP = ClassificadorNLP()


# ---------------------------------------------------------------------------
def gerar_protocolo() -> str:
    return "ZC-" + datetime.now().strftime("%Y%m%d") + "-" + "".join(random.choices(string.ascii_uppercase + string.digits, k=5))


def haversine_m(lat1, lng1, lat2, lng2) -> float:
    r = 6371000
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def buscar_duplicados(con, categoria: str, texto: str, lat: float, lng: float) -> list[dict]:
    """Mesma categoria, aberta, até 200 m e texto parecido (ou até 60 m, qualquer texto)."""
    abertas = con.execute("SELECT protocolo, texto_publico, lat, lng, grupo_id FROM solicitacoes "
                          "WHERE categoria=? AND status!='CONCLUIDA'", (categoria,)).fetchall()
    proximas = [r for r in abertas if r["lat"] is not None and haversine_m(lat, lng, r["lat"], r["lng"]) <= 200]
    if not proximas:
        return []
    vets = NLP.vetorizar([texto] + [r["texto_publico"] for r in proximas])
    sims = cosine_similarity(vets[0], vets[1:])[0]
    dups = []
    for r, s in zip(proximas, sims):
        d = haversine_m(lat, lng, r["lat"], r["lng"])
        if s >= 0.20 or d <= 60:
            dups.append({"protocolo": r["protocolo"], "grupo_id": r["grupo_id"], "similaridade": round(float(s), 3), "distancia_m": round(d)})
    return dups


def registrar(texto: str, lat: float, lng: float, bairro: str = "", contato: str = "",
              consentimento: bool = False, foto: bytes | None = None, origem: str = "cidadao",
              alerta_iot: bool = False, criado_em: str | None = None) -> dict:
    erros = governanca.validar_entrada(texto, lat, lng)
    if erros:
        raise HTTPException(422, detail=erros)

    texto_publico, pii = governanca.mascarar_pii(texto)
    nlp = NLP.analisar(texto_publico)

    resultado_visao, imagem_path = None, None
    protocolo = gerar_protocolo()
    if foto:
        try:
            rv, jpg_anon, _ = visao.analisar(foto)
        except ValueError as e:
            raise HTTPException(422, detail=[str(e)])
        resultado_visao = rv.dict()
        imagem_path = str(UPLOADS / f"{protocolo}.jpg")
        Path(imagem_path).write_bytes(jpg_anon)

    chuva = clima.chuva_prevista(lat, lng) if nlp.categoria == "alagamento_bueiro" else {"chuva_total_mm": 0}

    with db.conexao() as con:
        dups = buscar_duplicados(con, nlp.categoria, texto_publico, lat, lng)
        grupo = next((d["grupo_id"] for d in dups if d["grupo_id"]), None) or protocolo
        prio = priorizacao.calcular_prioridade(
            nlp.categoria, nlp.urgencia,
            resultado_visao["severidade"] if resultado_visao and nlp.categoria in ("buraco_via", "calcada_acessibilidade") else None,
            len(dups), alerta_iot, chuva.get("chuva_total_mm", 0))
        criado = criado_em or db.agora()
        prazo = (datetime.fromisoformat(criado) + timedelta(hours=prio["sla_horas"])).isoformat(timespec="seconds")
        msg = resposta.gerar_resposta(protocolo, nlp.categoria_legivel, nlp.categoria, prio["orgao"],
                                      prio["nivel"], prio["sla_horas"], len(dups))
        contato_hash = contato_cif = expira = None
        if contato and consentimento:
            contato_hash = governanca.pseudonimizar(contato)
            contato_cif = governanca.cifrar_demo(contato)
            expira = (datetime.fromisoformat(prazo) + timedelta(days=governanca.RETENCAO_CONTATO_DIAS)).isoformat(timespec="seconds")
        con.execute("""INSERT INTO solicitacoes (protocolo, criado_em, atualizado_em, texto_publico, pii_detectada,
            categoria, confianca, urgencia, lat, lng, bairro, orgao, prioridade_escore, prioridade_nivel, sla_horas,
            prazo, componentes, origem, grupo_id, imagem_path, visao, contato_hash, contato_cifrado,
            contato_expira_em, resposta) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (protocolo, criado, criado, texto_publico, json.dumps(pii), nlp.categoria, nlp.confianca,
                     nlp.urgencia, lat, lng, bairro, prio["orgao"], prio["escore"], prio["nivel"], prio["sla_horas"],
                     prazo, json.dumps(prio["componentes"]), origem, grupo, imagem_path,
                     json.dumps(resultado_visao) if resultado_visao else None, contato_hash, contato_cif, expira, msg))
        db.auditar(con, protocolo, "CRIADA", origem, {"pii_removida": pii, "categoria": nlp.categoria,
                                                       "confianca": nlp.confianca, "duplicados": len(dups)})
    return {"protocolo": protocolo, "categoria": nlp.categoria, "categoria_legivel": nlp.categoria_legivel,
            "confianca": nlp.confianca, "top3": nlp.top3, "urgencia": nlp.urgencia,
            "termos_urgencia": nlp.termos_urgencia, "pii_removida": pii, "texto_publico": texto_publico,
            "prioridade": prio, "prazo": prazo, "duplicados": dups, "visao": resultado_visao,
            "clima": chuva, "resposta": msg}


# ---------------------------------------------------------------------------
class LoginIn(BaseModel):
    usuario: str
    senha: str


class TextoIn(BaseModel):
    texto: str


class StatusIn(BaseModel):
    status: str
    categoria: str | None = None   # revisão humana da classificação da IA
    ator: str = "gestor"
    observacao: str = ""


class LeituraIn(BaseModel):
    sensor_id: str
    timestamp: str
    nivel_cm: float
    chuva_mm_h: float = 0
    temperatura_c: float | None = None
    lat: float
    lng: float
    bairro: str = ""
    anomalia_score: float = 0
    spike: bool = False
    alerta: bool = False


@app.get("/api/saude")
def saude():
    return {"ok": True, "versao": app.version}


@app.post("/api/login")
def login(body: LoginIn, request: Request):
    """Login do gestor: devolve um token válido por 8 h (enviar como 'Authorization: Bearer <token>')."""
    r = auth.login(body.usuario, body.senha, request.client.host if request.client else "?")
    with db.conexao() as con:
        db.auditar(con, None, "LOGIN_GESTOR", body.usuario)
    return r


@app.post("/api/classificar")
def classificar(body: TextoIn):
    """Prévia em tempo real para o formulário (não grava nada)."""
    t, pii = governanca.mascarar_pii(body.texto)
    r = NLP.analisar(t)
    return {"categoria": r.categoria, "categoria_legivel": r.categoria_legivel, "confianca": r.confianca,
            "top3": r.top3, "urgencia": r.urgencia, "termos_urgencia": r.termos_urgencia, "pii_detectada": pii}


@app.post("/api/solicitacoes", status_code=201)
async def criar_solicitacao(texto: str = Form(...), lat: float = Form(...), lng: float = Form(...),
                            bairro: str = Form(""), contato: str = Form(""), consentimento: bool = Form(False),
                            foto: UploadFile | None = File(None)):
    conteudo = await foto.read() if foto else None
    if conteudo and len(conteudo) > 8 * 1024 * 1024:
        raise HTTPException(413, "Foto maior que 8 MB")
    return registrar(texto, lat, lng, bairro, contato, consentimento, conteudo or None)


@app.get("/api/solicitacoes")
def listar(status: str | None = None, categoria: str | None = None, limite: int = 500,
           _gestor: str = Depends(auth.exigir_gestor)):
    q, args = "SELECT * FROM solicitacoes WHERE 1=1", []
    if status:
        q += " AND status=?"; args.append(status)
    if categoria:
        q += " AND categoria=?"; args.append(categoria)
    q += " ORDER BY prioridade_escore DESC, criado_em DESC LIMIT ?"; args.append(limite)
    with db.conexao() as con:
        return [db.linha_para_dict(r) for r in con.execute(q, args).fetchall()]


@app.get("/api/solicitacoes/{protocolo}")
def detalhe(protocolo: str):
    with db.conexao() as con:
        r = con.execute("SELECT * FROM solicitacoes WHERE protocolo=?", (protocolo.upper(),)).fetchone()
        if not r:
            raise HTTPException(404, "Protocolo não encontrado")
        hist = con.execute("SELECT ts, acao, ator, detalhe FROM auditoria WHERE protocolo=? ORDER BY id",
                           (protocolo.upper(),)).fetchall()
        d = db.linha_para_dict(r)
        d["historico"] = [dict(h) | {"detalhe": json.loads(h["detalhe"])} for h in hist]
        d["n_relatos_grupo"] = con.execute("SELECT COUNT(*) FROM solicitacoes WHERE grupo_id=?", (r["grupo_id"],)).fetchone()[0]
        return d


@app.patch("/api/solicitacoes/{protocolo}")
def atualizar_status(protocolo: str, body: StatusIn, gestor: str = Depends(auth.exigir_gestor)):
    if body.status not in STATUS_VALIDOS:
        raise HTTPException(422, f"Status deve ser um de {STATUS_VALIDOS}")
    with db.conexao() as con:
        cur = con.execute("UPDATE solicitacoes SET status=?, atualizado_em=? WHERE protocolo=?",
                          (body.status, db.agora(), protocolo.upper()))
        if cur.rowcount == 0:
            raise HTTPException(404, "Protocolo não encontrado")
        db.auditar(con, protocolo.upper(), f"STATUS_{body.status}", body.ator, {"obs": body.observacao})
        if body.categoria:
            if body.categoria not in priorizacao.ORGAOS:
                raise HTTPException(422, "Categoria inválida")
            con.execute("UPDATE solicitacoes SET categoria=?, orgao=? WHERE protocolo=?",
                        (body.categoria, priorizacao.ORGAOS[body.categoria], protocolo.upper()))
            db.auditar(con, protocolo.upper(), "RECLASSIFICADA_HUMANO", body.ator, {"nova_categoria": body.categoria})
    return {"protocolo": protocolo.upper(), "status": body.status, "categoria": body.categoria}


@app.get("/api/solicitacoes/{protocolo}/imagem")
def imagem(protocolo: str):
    with db.conexao() as con:
        r = con.execute("SELECT imagem_path FROM solicitacoes WHERE protocolo=?", (protocolo.upper(),)).fetchone()
    if not r or not r["imagem_path"] or not Path(r["imagem_path"]).exists():
        raise HTTPException(404, "Sem imagem")
    return FileResponse(r["imagem_path"], media_type="image/jpeg")


@app.get("/api/indicadores")
def indicadores():
    with db.conexao() as con:
        rows = [dict(r) for r in con.execute("SELECT * FROM solicitacoes").fetchall()]
        alertas = con.execute("SELECT COUNT(*) FROM leituras_sensor WHERE alerta=1").fetchone()[0]
    agora = datetime.now()
    concl = [r for r in rows if r["status"] == "CONCLUIDA"]
    no_prazo = sum(1 for r in concl if r["atualizado_em"] <= r["prazo"])
    abertas = [r for r in rows if r["status"] != "CONCLUIDA"]
    atrasadas = sum(1 for r in abertas if datetime.fromisoformat(r["prazo"]) < agora)
    tempos = [(datetime.fromisoformat(r["atualizado_em"]) - datetime.fromisoformat(r["criado_em"])).total_seconds() / 3600 for r in concl]
    grupos = Counter(r["grupo_id"] for r in rows)
    return {
        "total": len(rows), "abertas": len(abertas), "concluidas": len(concl), "atrasadas": atrasadas,
        "pct_concluidas_no_prazo": round(no_prazo / len(concl) * 100, 1) if concl else None,
        "tempo_medio_resolucao_h": round(sum(tempos) / len(tempos), 1) if tempos else None,
        "relatos_agrupados_pct": round(sum(c for c in grupos.values() if c > 1) / len(rows) * 100, 1) if rows else 0,
        "ocorrencias_unicas": len(grupos),
        "pii_mascarada": sum(1 for r in rows if r["pii_detectada"] and r["pii_detectada"] != "[]"),
        "alertas_iot": alertas,
        "por_categoria": {CATEGORIAS_LEGIVEIS.get(k, k): v for k, v in Counter(r["categoria"] for r in rows).most_common()},
        "por_status": dict(Counter(r["status"] for r in rows)),
        "por_prioridade": dict(sorted(Counter(r["prioridade_nivel"] for r in rows).items())),
        "por_bairro": dict(Counter(r["bairro"] or "—" for r in rows).most_common(8)),
        "por_origem": dict(Counter(r["origem"] for r in rows)),
    }


@app.post("/api/sensores/leitura", status_code=201)
def receber_leitura(l: LeituraIn):
    """Recebe leitura já analisada pela ponte MQTT. Se 'alerta', abre (ou reforça) solicitação automática."""
    criada = None
    with db.conexao() as con:
        con.execute("""INSERT INTO leituras_sensor (sensor_id, ts, nivel_cm, chuva_mm_h, temperatura_c, lat, lng, bairro,
                       anomalia_score, spike, alerta) VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                    (l.sensor_id, l.timestamp, l.nivel_cm, l.chuva_mm_h, l.temperatura_c, l.lat, l.lng, l.bairro,
                     l.anomalia_score, int(l.spike), int(l.alerta)))
        ja_aberta = con.execute("SELECT protocolo FROM solicitacoes WHERE origem='sensor_iot' AND status!='CONCLUIDA' "
                                "AND texto_publico LIKE ?", (f"%{l.sensor_id}%",)).fetchone()
    if l.alerta and not ja_aberta:
        texto = (f"ALERTA AUTOMÁTICO do sensor {l.sensor_id}: nível de água no bueiro subiu para {l.nivel_cm:.0f} cm "
                 f"com chuva de {l.chuva_mm_h:.0f} mm/h. Risco de alagamento, bueiro possivelmente entupido.")
        criada = registrar(texto, l.lat, l.lng, l.bairro, origem="sensor_iot", alerta_iot=True)["protocolo"]
    return {"ok": True, "solicitacao_criada": criada}


@app.get("/api/sensores")
def sensores(janela: int = 120):
    with db.conexao() as con:
        ids = [r[0] for r in con.execute("SELECT DISTINCT sensor_id FROM leituras_sensor").fetchall()]
        out = []
        for sid in ids:
            serie = [dict(r) for r in con.execute("SELECT * FROM leituras_sensor WHERE sensor_id=? ORDER BY id DESC LIMIT ?",
                                                  (sid, janela)).fetchall()][::-1]
            out.append({"sensor_id": sid, "bairro": serie[-1]["bairro"], "ultima": serie[-1], "serie": serie})
        return out


@app.get("/api/auditoria")
def auditoria(limite: int = 100):
    with db.conexao() as con:
        return [dict(r) for r in con.execute("SELECT * FROM auditoria ORDER BY id DESC LIMIT ?", (limite,)).fetchall()]


@app.get("/api/transparencia")
def transparencia():
    """O que guardamos e por quê (LGPD art. 9 — direito à informação)."""
    return {
        "dados_coletados": {
            "texto_do_relato": "armazenado com CPF, telefone, e-mail e placas mascarados",
            "localizacao": "coordenada do problema (não do cidadão) para encaminhamento",
            "foto": "opcional; metadados EXIF/GPS removidos e rostos desfocados",
            "contato": f"opcional e só com consentimento; pseudonimizado e apagado {governanca.RETENCAO_CONTATO_DIAS} dias após o prazo",
        },
        "finalidade": "triagem, encaminhamento e acompanhamento de problemas urbanos",
        "decisoes_automatizadas": "categoria e prioridade são sugeridas por IA; o gestor pode alterar (revisão humana, LGPD art. 20)",
        "compartilhamento": "apenas com o órgão público responsável pelo reparo",
    }
