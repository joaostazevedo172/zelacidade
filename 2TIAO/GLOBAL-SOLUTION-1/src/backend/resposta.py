"""
Geração da resposta ao cidadão (linguagem simples, cidadã).

Modo padrão: geração por TEMPLATE (determinística, auditável, sem custo e sem enviar
dados para terceiros) — escolha consciente por governança.
Modo opcional: se a variável ZELA_LLM_API_KEY estiver definida, um LLM reescreve a
mensagem em linguagem ainda mais simples. O texto enviado ao LLM já está com PII
mascarada. Na POC entregue, o modo LLM NÃO foi usado nos testes.
"""
from __future__ import annotations

import os

DICAS = {
    "alagamento_bueiro": "Em caso de chuva forte, evite a área alagada e não entre na água. Emergência: Defesa Civil 199.",
    "arvore_poda": "Se houver risco de queda sobre fios, mantenha distância e ligue 199 (Defesa Civil).",
    "iluminacao": "Se puder, informe o número da plaqueta do poste para agilizar o reparo.",
    "sinalizacao_semaforo": "Em cruzamento sem semáforo, redobre a atenção. Acidentes com vítimas: SAMU 192.",
    "buraco_via": "Fotos com algum objeto de referência (ex.: um chinelo) ajudam a estimar o tamanho.",
    "calcada_acessibilidade": "Relatos de acessibilidade ajudam a priorizar rotas para pessoas com deficiência.",
    "lixo_entulho": "Descarte de entulho pode ser feito gratuitamente nos ecopontos da sua cidade.",
}


def gerar_resposta(protocolo: str, categoria_legivel: str, categoria: str, orgao: str,
                   nivel: str, sla_horas: int, duplicados: int) -> str:
    prazo = f"{sla_horas // 24} dias" if sla_horas >= 48 else f"{sla_horas} horas"
    partes = [
        f"Recebemos seu relato. Protocolo: {protocolo}.",
        f"Identificamos o problema como \"{categoria_legivel}\" e já encaminhamos para: {orgao}.",
        f"Prioridade: {nivel}. Prazo estimado de atendimento: até {prazo}.",
    ]
    if duplicados:
        partes.append(f"Outras {duplicados} pessoa(s) relataram algo parecido perto daí — isso aumentou a prioridade.")
    partes.append(DICAS.get(categoria, ""))
    partes.append("Você pode acompanhar o andamento pelo número do protocolo.")
    texto = " ".join(p for p in partes if p)
    if os.getenv("ZELA_LLM_API_KEY"):
        texto = _reescrever_llm(texto)
    return texto


def _reescrever_llm(texto: str) -> str:  # pragma: no cover - opcional, fora da POC testada
    try:
        import httpx
        r = httpx.post(os.getenv("ZELA_LLM_URL", "https://api.openai.com/v1/chat/completions"),
                       headers={"Authorization": f"Bearer {os.getenv('ZELA_LLM_API_KEY')}"},
                       json={"model": os.getenv("ZELA_LLM_MODEL", "gpt-4o-mini"),
                             "messages": [{"role": "system", "content": "Reescreva em português simples, cordial, sem inventar informações, mantendo protocolo e prazos."},
                                          {"role": "user", "content": texto}]}, timeout=10)
        return r.json()["choices"][0]["message"]["content"]
    except Exception:
        return texto
