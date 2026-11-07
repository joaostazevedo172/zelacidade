"""
Robô de automação (RPA) do ZelaCidade — consome a API REST como um "atendente digital".

Fluxo (ver docs/processo_bpmn.md):
  1. Busca solicitações RECEBIDAS  -> agrupa por órgão responsável
  2. Gera um OFÍCIO por órgão (arquivo .txt) e um e-mail (.eml) na caixa de saída
  3. Marca cada solicitação como ENCAMINHADA (PATCH na API) -> auditoria registra "robo_rpa"
  4. Verifica SLA das abertas: prazo vencido -> ESCALADA + e-mail ao gestor
  5. Rotina LGPD: apaga dados de contato com retenção expirada
  6. Gera relatório diário (CSV + JSON) para o painel de transparência

Executar (com a API rodando):  python -m src.backend.rpa_bot --base-url http://localhost:8000
Agendar: cron/Agendador de Tarefas do Windows, ex. a cada 15 min.

Na POC, os e-mails NÃO são enviados: ficam em data/rpa_saida/outbox/ (simulação identificada).
"""
from __future__ import annotations

import argparse
import csv
import json
import os
from collections import defaultdict
from datetime import datetime
from email.message import EmailMessage
from pathlib import Path

import httpx

from . import db

ROOT = Path(__file__).resolve().parents[2]
SAIDA = ROOT / "data" / "rpa_saida"
EMAILS_ORGAOS = {  # endereços fictícios de demonstração
    "Secretaria de Infraestrutura - Conservação de Vias": "vias@prefeitura.exemplo.gov.br",
    "Departamento de Iluminação Pública": "ilume@prefeitura.exemplo.gov.br",
    "Limpeza Urbana": "limpeza@prefeitura.exemplo.gov.br",
    "Subprefeitura - Áreas Verdes": "verdes@prefeitura.exemplo.gov.br",
    "Drenagem Urbana / Defesa Civil": "drenagem@prefeitura.exemplo.gov.br",
    "Secretaria da Pessoa com Deficiência - Calçadas": "calcadas@prefeitura.exemplo.gov.br",
    "Engenharia de Tráfego": "trafego@prefeitura.exemplo.gov.br",
}


def _slug(s: str) -> str:
    from .nlp import remover_acentos
    return "".join(c if c.isalnum() else "_" for c in remover_acentos(s.lower()))[:40]


def gerar_oficio(orgao: str, itens: list[dict], data: str) -> str:
    linhas = [f"OFÍCIO AUTOMÁTICO ZelaCidade — {data}", f"Para: {orgao}", "",
              f"Encaminhamos {len(itens)} solicitação(ões) de munícipes, ordenadas por prioridade:", ""]
    for i, s in enumerate(sorted(itens, key=lambda x: -x["prioridade_escore"]), 1):
        linhas += [f"{i}. Protocolo {s['protocolo']} | {s['prioridade_nivel']} (escore {s['prioridade_escore']})",
                   f"   Local: {s.get('bairro') or '—'} ({s['lat']:.5f}, {s['lng']:.5f}) | Prazo: {s['prazo']}",
                   f"   Relato: {s['texto_publico'][:220]}", ""]
    linhas.append("Documento gerado automaticamente. Dados pessoais foram removidos conforme a LGPD.")
    return "\n".join(linhas)


def salvar_email(destino: str, assunto: str, corpo: str, pasta: Path) -> Path:
    msg = EmailMessage()
    msg["From"] = "robo@zelacidade.exemplo.gov.br"
    msg["To"] = destino
    msg["Subject"] = assunto
    msg.set_content(corpo)
    pasta.mkdir(parents=True, exist_ok=True)
    p = pasta / f"{datetime.now():%H%M%S}_{_slug(assunto)}.eml"
    p.write_bytes(bytes(msg))
    return p


def expurgar_contatos_expirados() -> int:
    with db.conexao() as con:
        cur = con.execute("UPDATE solicitacoes SET contato_hash=NULL, contato_cifrado=NULL WHERE "
                          "contato_expira_em IS NOT NULL AND contato_expira_em < ? AND contato_cifrado IS NOT NULL",
                          (db.agora(),))
        if cur.rowcount:
            db.auditar(con, None, "LGPD_EXPURGO_CONTATOS", "robo_rpa", {"registros": cur.rowcount})
        return cur.rowcount


def executar(cliente: httpx.Client, agora: datetime | None = None) -> dict:
    agora = agora or datetime.now()
    data = agora.strftime("%Y-%m-%d")
    pasta = SAIDA / data
    outbox = SAIDA / "outbox"
    pasta.mkdir(parents=True, exist_ok=True)

    # 1-3) encaminhamento
    recebidas = cliente.get("/api/solicitacoes", params={"status": "RECEBIDA"}).json()
    por_orgao: dict[str, list] = defaultdict(list)
    for s in recebidas:
        por_orgao[s["orgao"]].append(s)
    for orgao, itens in por_orgao.items():
        texto = gerar_oficio(orgao, itens, data)
        (pasta / f"oficio_{_slug(orgao)}.txt").write_text(texto, encoding="utf-8")
        salvar_email(EMAILS_ORGAOS.get(orgao, "central@prefeitura.exemplo.gov.br"),
                     f"[ZelaCidade] {len(itens)} novas solicitações - {orgao}", texto, outbox)
        for s in itens:
            cliente.patch(f"/api/solicitacoes/{s['protocolo']}",
                          json={"status": "ENCAMINHADA", "ator": "robo_rpa", "observacao": f"ofício {data}"})

    # 4) SLA
    escaladas = []
    for st in ("ENCAMINHADA", "EM_EXECUCAO"):
        for s in cliente.get("/api/solicitacoes", params={"status": st}).json():
            if datetime.fromisoformat(s["prazo"]) < agora:
                cliente.patch(f"/api/solicitacoes/{s['protocolo']}",
                              json={"status": "ESCALADA", "ator": "robo_rpa", "observacao": "SLA vencido"})
                escaladas.append(s["protocolo"])
    if escaladas:
        salvar_email("gestor@prefeitura.exemplo.gov.br", f"[ZelaCidade] {len(escaladas)} solicitações com SLA vencido",
                     "Protocolos escalados:\n" + "\n".join(escaladas), outbox)

    # 5) LGPD
    expurgados = expurgar_contatos_expirados()

    # 6) relatório
    todas = cliente.get("/api/solicitacoes").json()
    with open(pasta / "relatorio_diario.csv", "w", newline="", encoding="utf-8") as f:
        campos = ["protocolo", "criado_em", "categoria", "bairro", "prioridade_nivel", "status", "orgao", "prazo"]
        wr = csv.DictWriter(f, fieldnames=campos, extrasaction="ignore")
        wr.writeheader()
        wr.writerows(todas)
    resumo = {"data": data, "encaminhadas": len(recebidas), "oficios_gerados": len(por_orgao),
              "escaladas_sla": len(escaladas), "contatos_expurgados": expurgados,
              "indicadores": cliente.get("/api/indicadores").json()}
    (pasta / "resumo.json").write_text(json.dumps(resumo, indent=2, ensure_ascii=False), encoding="utf-8")
    return resumo


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://localhost:8000")
    a = ap.parse_args()
    with httpx.Client(base_url=a.base_url, timeout=30) as c:
        # o robô usa uma conta de gestor (credenciais por variável de ambiente; padrão = demonstração)
        tok = c.post("/api/login", json={"usuario": os.getenv("ZELA_GESTOR_USUARIO", "gestor"),
                                         "senha": os.getenv("ZELA_GESTOR_SENHA", "zelacidade2026")}).json()["token"]
        c.headers["Authorization"] = f"Bearer {tok}"
        r = executar(c)
    r.pop("indicadores")
    print(json.dumps(r, indent=2, ensure_ascii=False))
