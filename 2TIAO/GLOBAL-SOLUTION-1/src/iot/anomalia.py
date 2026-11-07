"""
Detecção de risco de alagamento a partir do nível de água em bueiros.

Duas abordagens combinadas:

1) AUTOENCODER (rede neural — mesma família dos VAEs estudados em IA Generativa)
   Treinado só com janelas "normais" (tempo seco). Ele aprende a REGERAR o padrão normal;
   quando o erro de reconstrução é alto, a janela é anômala. (MLPRegressor 12->6->3->6->12)

2) NEURÔNIO LIF (Leaky Integrate-and-Fire) — inspirado em computação neuromórfica
   O sensor vira "corrente" = taxa de subida do nível. A membrana integra essa corrente
   com vazamento; só dispara um SPIKE quando a subida é rápida E sustentada. Ruído isolado
   vaza antes de chegar ao limiar. Processamento orientado a eventos: só há comunicação
   quando há spike (economia de energia/rede num ESP32 real).
   Limite: é uma SIMULAÇÃO em software do modelo LIF, não hardware neuromórfico.

Regra de alerta:  nível >= 30 cm  OU  (spike LIF E anomalia do autoencoder E nível >= 15 cm)
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.neural_network import MLPRegressor

ROOT = Path(__file__).resolve().parents[2]
MODELO = ROOT / "src" / "iot" / "modelos" / "autoencoder_nivel.joblib"
JANELA = 12            # 12 leituras x 5 min = 1 hora
NIVEL_CRITICO = 30.0   # cm
NIVEL_ATENCAO = 15.0


def janelas(serie: np.ndarray, n: int = JANELA) -> np.ndarray:
    return np.array([serie[i - n:i] for i in range(n, len(serie) + 1)])


def normalizar(j: np.ndarray) -> np.ndarray:
    # nível relativo à linha de base seca (~8 cm), escala 0-1 para ~0-40 cm
    return (j - 8.0) / 32.0


def treinar(csv_path: Path = ROOT / "data" / "sensores_demo.csv", salvar: bool = True) -> dict:
    df = pd.read_csv(csv_path)
    X = []
    for _, g in df.groupby("sensor_id"):
        j = janelas(g["nivel_cm"].to_numpy())
        chuva = janelas(g["chuva_mm_h"].to_numpy())
        # só janelas de tempo seco E com nível na linha de base (exclui o escoamento pós-chuva)
        X.append(j[(chuva.max(axis=1) == 0) & (j.max(axis=1) < 12)])
    X = normalizar(np.vstack(X))
    ae = MLPRegressor(hidden_layer_sizes=(6, 3, 6), activation="tanh", max_iter=400, random_state=42)
    ae.fit(X, X)
    erros = ((ae.predict(X) - X) ** 2).mean(axis=1)
    limiar = float(np.percentile(erros, 99.5))
    if salvar:
        MODELO.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump({"modelo": ae, "limiar": limiar}, MODELO)
    return {"n_janelas_treino": len(X), "limiar_erro": limiar, "erro_medio_treino": float(erros.mean())}


@dataclass
class NeuronioLIF:
    tau: float = 4.0        # constante de vazamento (em passos)
    limiar: float = 1.0
    ganho: float = 0.6      # corrente por cm de subida em 5 min
    v: float = 0.0
    ultimo: float | None = None

    def passo(self, nivel: float) -> bool:
        corrente = 0.0 if self.ultimo is None else max(0.0, nivel - self.ultimo) * self.ganho
        self.ultimo = nivel
        self.v += -self.v / self.tau + corrente
        if self.v >= self.limiar:
            self.v = 0.0     # reset após disparo
            return True
        return False


@dataclass
class DetectorSensor:
    """Estado por sensor, usado em streaming pela ponte MQTT."""
    ae: dict = field(default=None)
    buffer: deque = field(default_factory=lambda: deque(maxlen=JANELA))
    lif: NeuronioLIF = field(default_factory=NeuronioLIF)

    def __post_init__(self):
        if self.ae is None:
            if not MODELO.exists():
                treinar()
            self.ae = joblib.load(MODELO)

    def processar(self, nivel: float) -> dict:
        self.buffer.append(nivel)
        spike = self.lif.passo(nivel)
        score = 0.0
        if len(self.buffer) == JANELA:
            x = normalizar(np.array(self.buffer))[None, :]
            erro = float(((self.ae["modelo"].predict(x) - x) ** 2).mean())
            score = erro / self.ae["limiar"]          # >1 = anômalo
        anomalo = score > 1.0
        alerta = nivel >= NIVEL_CRITICO or (spike and anomalo and nivel >= NIVEL_ATENCAO)
        return {"anomalia_score": round(score, 3), "anomalo": anomalo, "spike": spike, "alerta": alerta}


def avaliar(csv_path: Path = ROOT / "data" / "sensores_demo.csv") -> dict:
    """Compara LIF x limiar ingênuo de derivada e mede antecedência do alerta (dados SIMULADOS)."""
    df = pd.read_csv(csv_path)
    res = {}
    for sid, g in df.groupby("sensor_id"):
        g = g.reset_index(drop=True)
        det = DetectorSensor()
        saida = pd.DataFrame([det.processar(n) for n in g["nivel_cm"]])
        g = pd.concat([g, saida], axis=1)
        deriv = g["nivel_cm"].diff().fillna(0)
        ingenuo = deriv > 0.6                         # dispara se subiu > 0,6 cm em 5 min
        seco = g["chuva_mm_h"] == 0
        # primeiro instante crítico de cada evento vs primeiro alerta do sistema
        criticos = g.index[g["nivel_cm"] >= NIVEL_CRITICO]
        primeiro_alerta = g.index[g["alerta"]]
        primeiro_spike_chuva = g.index[g["spike"] & ~seco]
        antecedencia = None
        if len(criticos):
            ini = criticos[0]
            antes = [i for i in primeiro_spike_chuva if i <= ini]
            antecedencia = int((ini - antes[0]) * 5) if antes else 0
        res[sid] = {
            "leituras": len(g),
            "nivel_max_cm": round(float(g["nivel_cm"].max()), 1),
            "falsos_disparos_tempo_seco_LIF": int((g["spike"] & seco).sum()),
            "falsos_disparos_tempo_seco_ingenuo": int((ingenuo & seco).sum()),
            "spikes_durante_chuva_LIF": int((g["spike"] & ~seco).sum()),
            "alertas_emitidos": int(g["alerta"].sum()),
            "alertas_com_nivel_normal_(<15cm)": int((g["alerta"] & (g["nivel_cm"] < NIVEL_ATENCAO)).sum()),
            "antecedencia_spike_ate_nivel_critico_min": antecedencia,
            "primeiro_alerta_ts": g.loc[primeiro_alerta[0], "timestamp"] if len(primeiro_alerta) else None,
        }
    return res


if __name__ == "__main__":
    import json
    print(json.dumps(treinar(), indent=2))
    print(json.dumps(avaliar(), indent=2, ensure_ascii=False, default=float))
