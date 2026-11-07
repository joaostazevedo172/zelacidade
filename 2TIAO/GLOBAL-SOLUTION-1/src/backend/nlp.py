"""
Módulo de NLP do ZelaCidade.

Pipeline (técnicas estudadas no capítulo de NLP):
  1. Pré-processamento: minúsculas, remoção de acentos, remoção de pontuação,
     normalização de gírias/abreviações ("vc", "pra", "q", "ta"), remoção de stopwords.
  2. Representação: TF-IDF de palavras (1-2 gramas) + TF-IDF de caracteres (3-5 gramas),
     que tolera erros de digitação comuns em relatos de cidadãos.
  3. Classificação: Regressão Logística (multiclasse) -> categoria do problema.
  4. Urgência: léxico de risco (crianças, idosos, fio caído, acidente...) com pesos.
  5. Duplicidade: similaridade de cosseno entre vetores TF-IDF + distância geográfica.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, Pipeline

ROOT = Path(__file__).resolve().parents[2]
MODELO_PATH = ROOT / "src" / "backend" / "modelos" / "classificador_nlp.joblib"

STOPWORDS = set("""
a o as os um uma uns umas de do da dos das no na nos nas em por para pra com sem e ou que
se ao aos à às é ser foi está esta estao tem ter ja já mais muito muita aqui ali la lá isso
isto essa esse este esta bom dia boa tarde noite ola olá oi por favor favor obrigado obrigada
prefeitura gostaria informar moro anos vez terceira alguem alguém pode ver me meu minha
""".split())

GIRIAS = {"vc": "voce", "pq": "porque", "q": "que", "ta": "esta", "tá": "esta", "n": "nao",
          "naum": "nao", "tb": "tambem", "tbm": "tambem", "farol": "semaforo", "sinaleiro": "semaforo",
          "breu": "escuro", "rombo": "buraco", "lampada": "lampada"}

CATEGORIAS_LEGIVEIS = {
    "buraco_via": "Buraco / pavimentação",
    "iluminacao": "Iluminação pública",
    "lixo_entulho": "Lixo e entulho",
    "arvore_poda": "Árvore / poda",
    "alagamento_bueiro": "Alagamento / bueiro",
    "calcada_acessibilidade": "Calçada / acessibilidade",
    "sinalizacao_semaforo": "Sinalização / semáforo",
}

# Léxico de urgência: termo normalizado -> peso (0-1)
LEXICO_URGENCIA = {
    "risco de vida": 1.0, "fio caido": 1.0, "fiacao": 0.6, "desabar": 0.9, "caiu": 0.5,
    "acidente": 0.8, "crianca": 0.6, "criancas": 0.6, "idoso": 0.6, "idosos": 0.6,
    "cadeirante": 0.5, "escola": 0.4, "creche": 0.5, "hospital": 0.5, "posto de saude": 0.4,
    "invade as casas": 0.8, "entrou nas casas": 0.8, "ilhados": 0.7, "perigoso": 0.5,
    "urgente": 0.4, "risco de alagamento": 0.7, "alagamento": 0.2, "transbordou": 0.5, "socorro": 0.5, "machucou": 0.7, "assalto": 0.5, "dengue": 0.5,
    "bloqueando": 0.4, "fechou a rua": 0.6, "tombando": 0.7, "quase caindo": 0.7,
}


def remover_acentos(txt: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", txt) if unicodedata.category(c) != "Mn")


def preprocessar(texto: str) -> str:
    """Normaliza o texto do cidadão para o modelo."""
    t = remover_acentos(str(texto).lower())
    t = re.sub(r"\S+@\S+", " ", t)                 # e-mails
    t = re.sub(r"\d+", " ", t)                      # números (telefones, nºs de casa)
    t = re.sub(r"[^a-z\s]", " ", t)                 # pontuação
    tokens = [GIRIAS.get(tok, tok) for tok in t.split()]
    tokens = [tok for tok in tokens if tok not in STOPWORDS and len(tok) > 1]
    return " ".join(tokens)


def construir_pipeline() -> Pipeline:
    features = FeatureUnion([
        ("palavras", TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)),
        ("caracteres", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=2, sublinear_tf=True)),
    ])
    return Pipeline([
        ("tfidf", features),
        ("clf", LogisticRegression(max_iter=2000, C=4.0, class_weight="balanced")),
    ])


def treinar(csv_treino: Path, csv_holdout: Path | None = None, salvar: bool = True) -> dict:
    # imports só do treino: a API em produção (Vercel) não precisa de pandas
    import pandas as pd
    from sklearn.metrics import accuracy_score, classification_report, f1_score
    from sklearn.model_selection import train_test_split

    df = pd.read_csv(csv_treino)
    X = df["texto"].map(preprocessar)
    y = df["categoria"]
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
    modelo = construir_pipeline().fit(X_tr, y_tr)
    pred = modelo.predict(X_te)
    resultado = {
        "n_treino": len(X_tr), "n_teste": len(X_te),
        "acuracia_teste": round(accuracy_score(y_te, pred), 4),
        "f1_macro_teste": round(f1_score(y_te, pred, average="macro"), 4),
        "relatorio_teste": classification_report(y_te, pred, output_dict=True, zero_division=0),
    }
    if csv_holdout and Path(csv_holdout).exists():
        hd = pd.read_csv(csv_holdout)
        ph = modelo.predict(hd["texto"].map(preprocessar))
        resultado["acuracia_holdout_manual"] = round(accuracy_score(hd["categoria"], ph), 4)
        resultado["f1_macro_holdout_manual"] = round(f1_score(hd["categoria"], ph, average="macro"), 4)
        resultado["erros_holdout"] = [
            {"texto": t, "esperado": e, "previsto": p}
            for t, e, p in zip(hd["texto"], hd["categoria"], ph) if e != p
        ]
    # re-treina com tudo para produção
    modelo_final = construir_pipeline().fit(X, y)
    if salvar:
        MODELO_PATH.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(modelo_final, MODELO_PATH)
    return resultado


@dataclass
class ResultadoNLP:
    categoria: str
    categoria_legivel: str
    confianca: float
    top3: list[tuple[str, float]]
    urgencia: float
    termos_urgencia: list[str]
    texto_normalizado: str


class ClassificadorNLP:
    def __init__(self, caminho: Path = MODELO_PATH):
        if not caminho.exists():
            treinar(ROOT / "data" / "solicitacoes_demo.csv", ROOT / "data" / "holdout_manual.csv")
        self.modelo: Pipeline = joblib.load(caminho)

    def analisar(self, texto: str) -> ResultadoNLP:
        norm = preprocessar(texto)
        proba = self.modelo.predict_proba([norm])[0]
        classes = self.modelo.classes_
        ordem = np.argsort(proba)[::-1]
        cat = classes[ordem[0]]
        urg, termos = calcular_urgencia(texto)
        return ResultadoNLP(
            categoria=cat,
            categoria_legivel=CATEGORIAS_LEGIVEIS.get(cat, cat),
            confianca=round(float(proba[ordem[0]]), 3),
            top3=[(classes[i], round(float(proba[i]), 3)) for i in ordem[:3]],
            urgencia=urg, termos_urgencia=termos, texto_normalizado=norm,
        )

    def vetorizar(self, textos: list[str]):
        return self.modelo.named_steps["tfidf"].transform([preprocessar(t) for t in textos])


def calcular_urgencia(texto: str) -> tuple[float, list[str]]:
    t = remover_acentos(texto.lower())
    achados = [termo for termo in LEXICO_URGENCIA if termo in t]
    if not achados:
        return 0.0, []
    # combinação "ou-probabilística": 1 - prod(1 - p)
    score = 1 - float(np.prod([1 - LEXICO_URGENCIA[a] for a in achados]))
    if "!" in texto:
        score = min(1.0, score + 0.05)
    return round(score, 3), achados


if __name__ == "__main__":
    import json
    r = treinar(ROOT / "data" / "solicitacoes_demo.csv", ROOT / "data" / "holdout_manual.csv")
    r.pop("relatorio_teste")
    print(json.dumps(r, indent=2, ensure_ascii=False))
