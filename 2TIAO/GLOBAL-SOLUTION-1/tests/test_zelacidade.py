"""Testes automatizados do ZelaCidade.  Executar:  pytest -v tests/"""
import os
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp()
os.environ["ZELA_DB"] = os.path.join(TMP, "teste.db")
os.environ["ZELA_UPLOADS"] = os.path.join(TMP, "uploads")

import cv2  # noqa: E402
import numpy as np  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from src.backend import governanca, nlp, priorizacao, quantico_qubo, rpa_bot, visao  # noqa: E402
from src.backend.app import app  # noqa: E402
from src.iot.anomalia import DetectorSensor, NeuronioLIF  # noqa: E402

cli = TestClient(app)
publico = TestClient(app)  # sem login (cidadão)
_tok = cli.post("/api/login", json={"usuario": "gestor", "senha": "zelacidade2026"}).json()["token"]
cli.headers["Authorization"] = f"Bearer {_tok}"
IMG = ROOT / "data" / "imagens_demo"


def novo(texto, lat=-23.55, lng=-46.63, **extra):
    return cli.post("/api/solicitacoes", data={"texto": texto, "lat": lat, "lng": lng, **extra})


# ---------------- NLP ----------------
def test_preprocessamento_normaliza_girias_e_acentos():
    assert nlp.preprocessar("Vc viu q o farol tá QUEBRADO!!") == "voce viu semaforo quebrado"  # "esta" é stopword


@pytest.mark.parametrize("texto,esperado", [
    ("tem um buraco enorme na minha rua, carro caiu dentro", "buraco_via"),
    ("poste apagado faz uma semana, rua escura", "iluminacao"),
    ("bueiro entupido e a rua alaga sempre que chove", "alagamento_bueiro"),
    ("a árvore está quase caindo em cima da casa", "arvore_poda"),
])
def test_classificacao(texto, esperado):
    assert cli.post("/api/classificar", json={"texto": texto}).json()["categoria"] == esperado


def test_urgencia_detecta_termos_de_risco():
    score, termos = nlp.calcular_urgencia("Fio caído perto da escola, risco de vida!")
    assert score > 0.9 and "fio caido" in termos


# ---------------- Governança / LGPD ----------------
def test_mascaramento_pii():
    t, tipos = governanca.mascarar_pii("Meu CPF é 123.456.789-09, fone (11) 98765-4321, email a.b@x.com")
    assert "123.456" not in t and "98765" not in t and "a.b@x.com" not in t
    assert set(tipos) == {"CPF", "TELEFONE", "EMAIL"}


def test_cifra_demo_reversivel_e_pseudonimo_estavel():
    c = governanca.cifrar_demo("maria@email.com")
    assert c != "maria@email.com" and governanca.decifrar_demo(c) == "maria@email.com"
    assert governanca.pseudonimizar("Maria@Email.com ") == governanca.pseudonimizar("maria@email.com")


def test_api_nao_expoe_contato_e_mascara_texto():
    r = novo("O poste está apagado na rua da escola. Meu telefone é (11) 98765-4321",
             contato="maria@email.com", consentimento="true")
    assert r.status_code == 201
    d = cli.get(f"/api/solicitacoes/{r.json()['protocolo']}").json()
    assert "98765" not in d["texto_publico"]
    assert "contato_cifrado" not in d and "contato_hash" not in d


def test_validacao_rejeita_coordenada_fora_do_brasil():
    assert novo("buraco gigante na rua principal", lat=48.85, lng=2.35).status_code == 422


# ---------------- Priorização / duplicados ----------------
def test_prioridade_maior_com_urgencia_e_iot():
    baixa = priorizacao.calcular_prioridade("lixo_entulho", 0, None, 0)
    alta = priorizacao.calcular_prioridade("alagamento_bueiro", 0.9, None, 3, alerta_iot=True, chuva_prevista_mm=30)
    assert alta["escore"] > baixa["escore"] and alta["sla_horas"] < baixa["sla_horas"]


def test_duplicados_proximos_sao_agrupados():
    a = novo("Buraco enorme no asfalto da Rua Bela Vista", lat=-23.6001, lng=-46.7001).json()
    b = novo("Tem uma cratera no asfalto da rua Bela Vista", lat=-23.6003, lng=-46.7002).json()
    assert b["duplicados"] and b["duplicados"][0]["protocolo"] == a["protocolo"]
    assert b["prioridade"]["componentes"]["relatos_duplicados"] > 0


# ---------------- Visão computacional ----------------
def test_segmentacao_imagens_sinteticas_iou():
    import json
    meta = json.loads((IMG / "gabarito.json").read_text())
    ious = []
    for m in meta:
        _, _, mask = visao.analisar((IMG / m["arquivo"]).read_bytes())
        gt = cv2.imread(str(IMG / m["arquivo"].replace(".jpg", "_mask.png")), 0)
        ious.append(visao.iou(mask, gt))
    assert np.mean(ious) > 0.85


def test_foto_sem_buraco_tem_severidade_zero():
    r, _, _ = visao.analisar((IMG / "asfalto_00.jpg").read_bytes())
    assert r.severidade == 0 and r.qualidade_ok


def test_upload_foto_api_e_imagem_anonimizada():
    with open(IMG / "asfalto_04.jpg", "rb") as f:
        r = cli.post("/api/solicitacoes", data={"texto": "buraco enorme no meio da pista", "lat": -23.51, "lng": -46.61},
                     files={"foto": ("f.jpg", f, "image/jpeg")})
    assert r.status_code == 201 and r.json()["visao"]["severidade"] > 0.4
    assert cli.get(f"/api/solicitacoes/{r.json()['protocolo']}/imagem").status_code == 200


def test_arquivo_invalido_rejeitado():
    r = cli.post("/api/solicitacoes", data={"texto": "buraco enorme no meio da pista", "lat": -23.5, "lng": -46.6},
                 files={"foto": ("x.jpg", b"isto nao e imagem", "image/jpeg")})
    assert r.status_code == 422


# ---------------- IoT / redes neurais / neuromórfico ----------------
def test_lif_ignora_ruido_e_dispara_em_subida_rapida():
    lif = NeuronioLIF()
    ruido = [8 + np.sin(i) * 0.3 for i in range(50)]
    assert not any(lif.passo(n) for n in ruido)
    subida = [8 + i * 2 for i in range(10)]
    assert any(lif.passo(n) for n in subida)


def test_autoencoder_marca_anomalia_na_enchente():
    det = DetectorSensor()
    normais = [det.processar(8 + np.random.normal(0, .2)) for _ in range(20)]
    assert not any(r["anomalo"] for r in normais[12:])
    enchente = [det.processar(8 + i * 3) for i in range(12)]
    assert enchente[-1]["anomalo"] and enchente[-1]["alerta"]


def test_leitura_iot_com_alerta_abre_solicitacao_unica():
    base = {"sensor_id": "BUE-TESTE", "timestamp": "2026-10-03T17:30:00", "nivel_cm": 35, "chuva_mm_h": 45,
            "lat": -23.56, "lng": -46.65, "bairro": "Teste", "anomalia_score": 3.0, "spike": True, "alerta": True}
    p1 = cli.post("/api/sensores/leitura", json=base).json()["solicitacao_criada"]
    p2 = cli.post("/api/sensores/leitura", json=base).json()["solicitacao_criada"]
    assert p1 and p2 is None
    d = cli.get(f"/api/solicitacoes/{p1}").json()
    assert d["origem"] == "sensor_iot" and d["categoria"] == "alagamento_bueiro"


# ---------------- RPA ----------------
def test_robo_rpa_encaminha_e_escala():
    novo("Semáforo quebrado no cruzamento perigoso", lat=-23.40, lng=-46.40)
    resumo = rpa_bot.executar(cli)
    assert resumo["encaminhadas"] >= 1 and resumo["oficios_gerados"] >= 1
    assert not cli.get("/api/solicitacoes", params={"status": "RECEBIDA"}).json()
    # simula o futuro: tudo vence o SLA
    resumo2 = rpa_bot.executar(cli, agora=datetime.now() + timedelta(days=30))
    assert resumo2["escaladas_sla"] >= 1


def test_revisao_humana_reclassifica():
    p = novo("lixo jogado na esquina da praça").json()["protocolo"]
    r = cli.patch(f"/api/solicitacoes/{p}", json={"status": "EM_EXECUCAO", "categoria": "arvore_poda"})
    assert r.status_code == 200
    d = cli.get(f"/api/solicitacoes/{p}").json()
    assert d["categoria"] == "arvore_poda" and any(h["acao"] == "RECLASSIFICADA_HUMANO" for h in d["historico"])


def test_indicadores():
    i = cli.get("/api/indicadores").json()
    assert i["total"] > 0 and "por_categoria" in i


# ---------------- Quântico (QUBO) ----------------
def test_qubo_respeita_restricoes():
    dist = np.array([[1.0, 9.0], [9.0, 1.0]])
    x, _ = quantico_qubo.resolver_forca_bruta(quantico_qubo.montar_qubo(dist, np.array([.5, .5])))
    assert x.reshape(2, 2).tolist() == [[1, 0], [0, 1]]


# ---------------- Autenticação do gestor ----------------
def test_area_do_gestor_exige_login():
    assert publico.get("/api/solicitacoes").status_code == 401
    assert publico.patch("/api/solicitacoes/ZC-X", json={"status": "CONCLUIDA"}).status_code == 401
    assert publico.get("/api/solicitacoes", headers={"Authorization": "Bearer token-falso.abc"}).status_code == 401


def test_cidadao_acompanha_sem_login():
    p = novo("poste apagado na frente da escola faz uma semana").json()["protocolo"]
    assert publico.get(f"/api/solicitacoes/{p}").status_code == 200


def test_senha_errada_e_limite_de_tentativas():
    from src.backend import auth
    auth._tentativas.clear()
    for _ in range(5):
        assert publico.post("/api/login", json={"usuario": "gestor", "senha": "errada"}).status_code == 401
    assert publico.post("/api/login", json={"usuario": "gestor", "senha": "zelacidade2026"}).status_code == 429
    auth._tentativas.clear()


def test_senha_guardada_como_hash():
    from src.backend import auth
    assert "zelacidade2026" not in auth.SENHA_HASH and auth.conferir("zelacidade2026", auth.SENHA_HASH)
