"""
Popula data/zelacidade.db com 180 solicitações DE DEMONSTRAÇÃO (tiradas de solicitacoes_demo.csv)
passando pelo pipeline real (LGPD -> NLP -> duplicados -> prioridade -> resposta).
Status e datas de conclusão são SORTEADOS para o painel ter histórico — são simulados.

Uso: python scripts/popular_banco_demo.py
"""
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
(ROOT / "data" / "zelacidade.db").unlink(missing_ok=True)

import pandas as pd  # noqa: E402

from src.backend import db  # noqa: E402
from src.backend.app import registrar  # noqa: E402

random.seed(7)
df = pd.read_csv(ROOT / "data" / "solicitacoes_demo.csv").sample(180, random_state=7)
agora = datetime.now()
for i, r in enumerate(df.itertuples()):
    criado = agora - timedelta(hours=random.uniform(2, 24 * 20))
    # concentra alguns relatos num mesmo ponto para demonstrar agrupamento de duplicados
    lat, lng = (r.lat, r.lng) if i % 9 else (-23.5612, -46.6551)
    out = registrar(r.texto, lat, lng, r.bairro, criado_em=criado.isoformat(timespec="seconds"))
    sorteio = random.random()
    with db.conexao() as con:
        if sorteio < 0.45:
            horas = random.uniform(4, out["prioridade"]["sla_horas"] * 1.3)
            con.execute("UPDATE solicitacoes SET status='CONCLUIDA', atualizado_em=? WHERE protocolo=?",
                        ((criado + timedelta(hours=horas)).isoformat(timespec="seconds"), out["protocolo"]))
            db.auditar(con, out["protocolo"], "STATUS_CONCLUIDA", "demo_simulado")
        elif sorteio < 0.75:
            con.execute("UPDATE solicitacoes SET status=? WHERE protocolo=?",
                        (random.choice(["ENCAMINHADA", "EM_EXECUCAO"]), out["protocolo"]))
print("banco de demonstração criado:", db.DB_PATH)

# ---------------------------------------------------------------------------
# Leituras de sensores (SIMULADAS) do evento de chuva de 03/10, passando pelo
# mesmo detector da ponte MQTT (autoencoder + LIF). Assim o painel da versão
# online (Vercel, sem broker MQTT) também mostra sensores e alertas.
import shutil  # noqa: E402

from src.backend.app import LeituraIn, receber_leitura  # noqa: E402
from src.iot.anomalia import DetectorSensor  # noqa: E402

sens = pd.read_csv(ROOT / "data" / "sensores_demo.csv")
for sid, g in sens.groupby("sensor_id"):
    det = DetectorSensor()
    for n in g[g.timestamp < "2026-10-03T15:00"]["nivel_cm"].tail(12):
        det.processar(n)
    for r in g[(g.timestamp >= "2026-10-03T15:00") & (g.timestamp < "2026-10-03T21:00")].itertuples():
        out = det.processar(float(r.nivel_cm))
        receber_leitura(LeituraIn(sensor_id=sid, timestamp=r.timestamp, nivel_cm=r.nivel_cm, chuva_mm_h=r.chuva_mm_h,
                                  temperatura_c=r.temperatura_c, lat=r.lat, lng=r.lng, bairro=r.bairro,
                                  anomalia_score=out["anomalia_score"], spike=out["spike"], alerta=out["alerta"]))
shutil.copy(db.DB_PATH, ROOT / "data" / "zelacidade_demo.db")
print("cópia para a demonstração online: data/zelacidade_demo.db")
