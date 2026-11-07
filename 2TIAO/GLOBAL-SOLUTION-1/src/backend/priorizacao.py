"""
Regras de negócio: prioridade, SLA e encaminhamento automático para o órgão responsável.

Escore de prioridade (0-100), explicável — cada componente aparece no JSON de resposta:
  base da categoria (risco intrínseco)          até 35
  urgência detectada no texto (NLP)             até 25
  severidade da foto (visão computacional)      até 15
  reforço por relatos duplicados próximos       até 15
  alerta de sensor IoT / previsão de chuva      até 20  (só alagamento/bueiro)
  (soma limitada a 100)
"""
from __future__ import annotations

ORGAOS = {
    "buraco_via": "Secretaria de Infraestrutura - Conservação de Vias",
    "iluminacao": "Departamento de Iluminação Pública",
    "lixo_entulho": "Limpeza Urbana",
    "arvore_poda": "Subprefeitura - Áreas Verdes",
    "alagamento_bueiro": "Drenagem Urbana / Defesa Civil",
    "calcada_acessibilidade": "Secretaria da Pessoa com Deficiência - Calçadas",
    "sinalizacao_semaforo": "Engenharia de Tráfego",
}

BASE_CATEGORIA = {
    "alagamento_bueiro": 30, "arvore_poda": 28, "sinalizacao_semaforo": 27, "buraco_via": 24,
    "iluminacao": 20, "calcada_acessibilidade": 20, "lixo_entulho": 16,
}

# (limite inferior do escore, nível, SLA em horas)
NIVEIS = [(70, "P1 - Crítica", 24), (50, "P2 - Alta", 72), (30, "P3 - Média", 168), (0, "P4 - Baixa", 360)]


def calcular_prioridade(categoria: str, urgencia_nlp: float, severidade_img: float | None,
                        n_duplicados: int, alerta_iot: bool = False, chuva_prevista_mm: float = 0.0) -> dict:
    comp = {
        "categoria": BASE_CATEGORIA.get(categoria, 15) / 30 * 35,
        "urgencia_texto": urgencia_nlp * 25,
        "severidade_foto": (severidade_img or 0) * 15,
        "relatos_duplicados": min(n_duplicados, 5) / 5 * 15,
        "iot_clima": 0.0,
    }
    if categoria == "alagamento_bueiro":
        comp["iot_clima"] = (14 if alerta_iot else 0) + min(chuva_prevista_mm / 20, 1) * 6
    comp = {k: round(min(v, 35), 1) for k, v in comp.items()}
    escore = round(min(sum(comp.values()), 100), 1)
    for limite, nivel, sla in NIVEIS:
        if escore >= limite:
            return {"escore": escore, "nivel": nivel, "sla_horas": sla, "componentes": comp,
                    "orgao": ORGAOS.get(categoria, "Central de Atendimento")}
    raise RuntimeError("inalcançável")
