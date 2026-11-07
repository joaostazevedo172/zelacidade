"""
Reproduz TODAS as métricas e figuras de evidência usadas no PDF/README.
Saídas: docs/metricas.json e docs/img/*.png
Uso: python scripts/avaliar_modelos.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import cv2  # noqa: E402
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.metrics import ConfusionMatrixDisplay  # noqa: E402
from sklearn.model_selection import train_test_split  # noqa: E402

from src.backend import nlp, visao  # noqa: E402
from src.iot import anomalia  # noqa: E402

IMG = ROOT / "docs" / "img"
IMG.mkdir(parents=True, exist_ok=True)
DADOS = ROOT / "data"
met = {}

# ---- NLP ----
r = nlp.treinar(DADOS / "solicitacoes_demo.csv", DADOS / "holdout_manual.csv")
met["nlp"] = {k: v for k, v in r.items() if k != "relatorio_teste"}
met["nlp"]["f1_por_classe_teste"] = {k: round(v["f1-score"], 3) for k, v in r["relatorio_teste"].items() if k in nlp.CATEGORIAS_LEGIVEIS}
df = pd.read_csv(DADOS / "solicitacoes_demo.csv")
X = df["texto"].map(nlp.preprocessar)
X_tr, X_te, y_tr, y_te = train_test_split(X, df["categoria"], test_size=0.2, random_state=42, stratify=df["categoria"])
m = nlp.construir_pipeline().fit(X_tr, y_tr)
hd = pd.read_csv(DADOS / "holdout_manual.csv")
fig, ax = plt.subplots(1, 2, figsize=(15, 6.5))
for a, (Xe, ye, tit) in zip(ax, [(X_te, y_te, "Teste (20% sintético)"), (hd["texto"].map(nlp.preprocessar), hd["categoria"], "Holdout escrito à mão (n=28)")]):
    ConfusionMatrixDisplay.from_predictions(ye, m.predict(Xe), ax=a, xticks_rotation=45, cmap="Blues", colorbar=False)
    a.set_title(tit)
plt.tight_layout(); plt.savefig(IMG / "nlp_matriz_confusao.png", dpi=130); plt.close()

# ---- Visão computacional ----
meta = json.loads((DADOS / "imagens_demo" / "gabarito.json").read_text())
linhas = []
for item in meta:
    b = (DADOS / "imagens_demo" / item["arquivo"]).read_bytes()
    res, _, mask = visao.analisar(b)
    gt = cv2.imread(str(DADOS / "imagens_demo" / item["arquivo"].replace(".jpg", "_mask.png")), 0)
    linhas.append({"arquivo": item["arquivo"], "buracos_reais": item["n_buracos"], "regioes_detectadas": res.n_regioes,
                   "area_real_pct": item["area_danificada_pct"], "area_detectada_pct": res.area_danificada_pct,
                   "iou": round(visao.iou(mask, gt), 3), "severidade": res.severidade})
met["visao"] = {"imagens": linhas, "iou_medio": round(float(np.mean([l["iou"] for l in linhas])), 3),
                "acerto_presenca_buraco": float(np.mean([(l["buracos_reais"] > 0) == (l["regioes_detectadas"] > 0) for l in linhas]))}
fig, ax = plt.subplots(3, 3, figsize=(13, 10))
for row, nome in enumerate(["asfalto_03.jpg", "asfalto_08.jpg", "asfalto_04.jpg"]):
    img = cv2.imread(str(DADOS / "imagens_demo" / nome))
    _, _, mask = visao.analisar((DADOS / "imagens_demo" / nome).read_bytes())
    gt = cv2.imread(str(DADOS / "imagens_demo" / nome.replace(".jpg", "_mask.png")), 0)
    iou = next(l["iou"] for l in linhas if l["arquivo"] == nome)
    for col, (im, t) in enumerate([(img, f"{nome} (original sintético)"), (visao.sobrepor(img, mask), f"Detectado (IoU {iou})"), (gt, "Gabarito")]):
        ax[row, col].imshow(cv2.cvtColor(im, cv2.COLOR_BGR2RGB) if im.ndim == 3 else im, cmap="gray")
        ax[row, col].set_title(t, fontsize=10); ax[row, col].axis("off")
plt.tight_layout(); plt.savefig(IMG / "visao_segmentacao.png", dpi=110); plt.close()

# ---- IoT: autoencoder + LIF ----
met["iot_autoencoder"] = anomalia.treinar()
met["iot_avaliacao"] = anomalia.avaliar()
s = pd.read_csv(DADOS / "sensores_demo.csv")
g = s[(s.sensor_id == "BUE-001") & (s.timestamp >= "2026-10-03T14:00") & (s.timestamp < "2026-10-04T00:00")].reset_index(drop=True)
hist = s[(s.sensor_id == "BUE-001") & (s.timestamp < "2026-10-03T14:00")]
det = anomalia.DetectorSensor()
for n in hist["nivel_cm"].tail(12):
    det.processar(n)
out = pd.DataFrame([det.processar(n) | {"v": det.lif.v} for n in g["nivel_cm"]])
t = pd.to_datetime(g["timestamp"])
fig, ax = plt.subplots(3, 1, figsize=(12, 8), sharex=True)
ax[0].plot(t, g["nivel_cm"], label="nível (cm)"); ax[0].axhline(30, color="r", ls="--", label="crítico 30 cm")
ax[0].bar(t, g["chuva_mm_h"] / 3, width=0.003, alpha=.3, label="chuva (mm/h ÷3)")
ax[0].scatter(t[out.alerta], g["nivel_cm"][out.alerta], color="r", s=12, zorder=3, label="alerta")
ax[0].legend(loc="upper right"); ax[0].set_title("BUE-001 — evento de chuva de 03/10 (dados SIMULADOS)")
ax[1].plot(t, out["v"], color="purple", label="potencial de membrana LIF")
ax[1].scatter(t[out.spike], [1.0] * out.spike.sum(), marker="|", s=200, color="k", label="spike")
ax[1].axhline(1.0, color="gray", ls=":"); ax[1].legend(loc="upper right")
ax[2].plot(t, out["anomalia_score"].clip(lower=1e-2), color="darkorange", label="erro de reconstrução / limiar (autoencoder)")
ax[2].axhline(1, color="gray", ls=":"); ax[2].set_yscale("log"); ax[2].set_ylim(1e-2, 1e3); ax[2].legend(loc="upper right")
plt.tight_layout(); plt.savefig(IMG / "iot_lif_autoencoder.png", dpi=120); plt.close()

(ROOT / "docs" / "metricas.json").write_text(json.dumps(met, indent=2, ensure_ascii=False, default=float), encoding="utf-8")
print(json.dumps({"nlp_acc_teste": met["nlp"]["acuracia_teste"], "nlp_acc_holdout": met["nlp"]["acuracia_holdout_manual"],
                  "iou_medio": met["visao"]["iou_medio"], "presenca": met["visao"]["acerto_presenca_buraco"]}, indent=1))
