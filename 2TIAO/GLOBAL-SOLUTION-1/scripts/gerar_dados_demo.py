"""
Gera as BASES DE DEMONSTRAÇÃO (SINTÉTICAS) do ZelaCidade.

ATENÇÃO: todos os dados produzidos por este script são SIMULADOS.
- As categorias foram inspiradas nos serviços de zeladoria do SP156
  (tapa-buraco, poda, limpeza, iluminação, drenagem, calçadas, sinalização).
- Nenhum texto foi copiado de pessoas reais; nomes de ruas e bairros são
  genéricos ou comuns a várias cidades brasileiras.

Saídas (pasta data/):
  solicitacoes_demo.csv   -> 1.400 relatos rotulados (treino/validação do NLP)
  holdout_manual.csv      -> relatos escritos à mão, fora do gerador (teste de generalização)
  imagens_demo/           -> fotos sintéticas de asfalto com buracos + máscaras-gabarito
  sensores_demo.csv       -> 7 dias de leituras simuladas de nível de água em bueiros

Uso:  python scripts/gerar_dados_demo.py
"""
from __future__ import annotations

import csv
import json
import math
import random
from datetime import datetime, timedelta
from pathlib import Path

import cv2
import numpy as np

SEED = 42
random.seed(SEED)
np.random.seed(SEED)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
IMG_DIR = DATA / "imagens_demo"

# ---------------------------------------------------------------------------
# 1) Relatos de cidadãos
# ---------------------------------------------------------------------------
RUAS = ["Rua das Flores", "Av. Brasil", "Rua São João", "Rua Sete de Setembro",
        "Av. Paulista", "Rua XV de Novembro", "Rua Dom Pedro II", "Rua das Palmeiras",
        "Av. Santos Dumont", "Rua Tiradentes", "Rua da Paz", "Travessa Esperança",
        "Rua Rio Branco", "Av. Independência", "Rua Bela Vista", "Rua do Comércio"]
BAIRROS = ["Centro", "Vila Nova", "Jardim América", "Parque São Lucas", "Vila Mariana",
           "Jardim das Oliveiras", "Cidade Nova", "Vila Esperança", "Jardim Primavera",
           "Parque Industrial", "Vila Operária", "Jardim Europa"]
REFERENCIAS = ["perto da escola", "na frente do posto de saúde", "ao lado da padaria",
               "em frente ao ponto de ônibus", "na esquina com a praça", "perto do mercado",
               "na frente da creche", "do lado da igreja", "perto do hospital", ""]

CATEGORIAS = {
    "buraco_via": {
        "nucleo": ["tem um buraco enorme", "a rua está cheia de buracos", "abriu uma cratera",
                   "o asfalto afundou", "buraco gigante no meio da pista", "asfalto todo esburacado",
                   "o tapa-buraco que fizeram já abriu de novo", "tem uma vala aberta no asfalto",
                   "a pista está toda remendada e com buracos", "buraco fundo na faixa da direita"],
        "efeito": ["os carros desviam e quase batem", "já estourou pneu de vários carros",
                   "motoqueiro caiu ontem", "os ônibus passam devagar", "vira poça quando chove",
                   "está danificando os carros"],
    },
    "iluminacao": {
        "nucleo": ["o poste está apagado", "a lâmpada do poste queimou", "a rua inteira está sem luz",
                   "a luz do poste fica piscando", "poste apagado há semanas",
                   "a iluminação pública não funciona", "a lâmpada fica acesa de dia e apagada à noite",
                   "três postes seguidos sem iluminação", "a praça está escura, sem luz nenhuma"],
        "efeito": ["fica muito perigoso à noite", "teve assalto por causa do escuro",
                   "as pessoas têm medo de passar", "os alunos saem da escola no escuro",
                   "não dá pra ver nada à noite"],
    },
    "lixo_entulho": {
        "nucleo": ["jogaram entulho na calçada", "o lixo não é recolhido há dias",
                   "tem um descarte irregular de sofá e móveis", "acumulou muito lixo na esquina",
                   "a caçamba está transbordando", "fizeram um lixão no terreno baldio",
                   "o caminhão de lixo não passou essa semana", "sacos de lixo espalhados pela rua"],
        "efeito": ["está cheio de rato e barata", "o cheiro está insuportável",
                   "está juntando mosquito da dengue", "bloqueou a passagem dos pedestres",
                   "os cachorros rasgam os sacos"],
    },
    "arvore_poda": {
        "nucleo": ["a árvore está inclinada", "um galho grande está quase caindo",
                   "a árvore caiu na calçada", "precisa podar a árvore", "os galhos estão encostando nos fios",
                   "a raiz da árvore levantou tudo", "árvore com cupim e oca por dentro",
                   "caiu um galho enorme depois do vento"],
        "efeito": ["pode cair em cima de alguém", "está bloqueando a rua", "encostou na fiação",
                   "tem risco de cair em cima das casas", "ninguém consegue passar"],
    },
    "alagamento_bueiro": {
        "nucleo": ["o bueiro está entupido", "a rua alaga toda vez que chove",
                   "a boca de lobo está cheia de lixo", "a água invade as casas quando chove",
                   "o córrego transbordou", "a galeria pluvial está entupida",
                   "a tampa do bueiro sumiu", "ficou tudo alagado depois da chuva forte"],
        "efeito": ["a água entrou nas casas", "os carros ficam ilhados", "as crianças não conseguem ir pra escola",
                   "o esgoto volta pela rua", "perdemos móveis na última chuva"],
    },
    "calcada_acessibilidade": {
        "nucleo": ["a calçada está toda quebrada", "não tem rampa para cadeirante",
                   "a rampa de acessibilidade está destruída", "o piso tátil foi arrancado",
                   "a calçada é muito estreita e cheia de degraus", "tem um degrau enorme no passeio",
                   "o passeio está esburacado", "obstáculo no meio da calçada"],
        "efeito": ["cadeirante não consegue passar", "idosos já caíram aqui",
                   "as mães com carrinho de bebê andam pela rua", "pessoa cega tropeçou",
                   "tem que andar no meio dos carros"],
    },
    "sinalizacao_semaforo": {
        "nucleo": ["o semáforo está quebrado", "o farol está desligado", "a faixa de pedestre apagou",
                   "a placa de pare caiu", "o sinal fica sempre vermelho", "falta sinalização no cruzamento",
                   "a pintura da faixa sumiu", "o semáforo de pedestre não abre"],
        "efeito": ["quase teve acidente", "os carros não param", "é um cruzamento perigoso",
                   "as crianças atravessam correndo", "vira um caos no horário de pico"],
    },
}

ABERTURAS = ["", "Bom dia, ", "Olá, ", "Por favor, ", "Socorro, ", "Gostaria de informar que ",
             "Moro aqui há anos e ", "Pela terceira vez: ", "Prefeitura, ", "Boa noite. "]
FECHOS = ["", " Por favor resolvam.", " Já reclamei antes e nada.", " Aguardo retorno.",
          " Urgente!", " Obrigado.", " Isso é um descaso.", " Alguém pode ver isso?"]
URGENTES = [" Tem criança passando toda hora.", " É muito perigoso, risco de acidente.",
            " Um idoso já se machucou.", " Tem fio caído perto.", " Risco de vida!"]

# PII sintética para testar o mascaramento LGPD (números inválidos/fictícios)
PII = [" Meu telefone é (11) 98765-4321.", " Meu CPF é 123.456.789-09.",
       " Contato: maria.silva@email.com", ""]


def _ruido(texto: str) -> str:
    """Imita escrita informal: minúsculas, sem acento, abreviações e erros de digitação."""
    if random.random() < 0.35:
        texto = texto.lower()
    if random.random() < 0.25:
        tabela = str.maketrans("áàâãéêíóôõúç", "aaaaeeiooouc")
        texto = texto.translate(tabela)
    if random.random() < 0.2:
        for a, b in [(" você", " vc"), (" para ", " pra "), (" que ", " q "), (" está", " ta"), (" não", " n")]:
            texto = texto.replace(a, b)
    if random.random() < 0.15 and len(texto) > 20:
        i = random.randint(5, len(texto) - 5)
        texto = texto[:i] + texto[i + 1:]  # letra engolida
    return texto


def gerar_relatos(n_por_cat: int = 200) -> list[dict]:
    linhas = []
    base = datetime(2026, 9, 1, 7, 0)
    for cat, voc in CATEGORIAS.items():
        for _ in range(n_por_cat):
            rua, bairro = random.choice(RUAS), random.choice(BAIRROS)
            ref = random.choice(REFERENCIAS)
            local = f"na {rua}, {bairro}" + (f", {ref}" if ref else "")
            urg = random.random() < 0.25
            partes = [random.choice(ABERTURAS) + random.choice(voc["nucleo"]) + " " + local + "."]
            if random.random() < 0.7:
                partes.append(" " + random.choice(voc["efeito"]).capitalize() + ".")
            if urg:
                partes.append(random.choice(URGENTES))
            # 10% dos relatos mencionam um 2º problema (ambiguidade proposital)
            if random.random() < 0.10:
                outra = random.choice([c for c in CATEGORIAS if c != cat])
                partes.append(" Também " + random.choice(CATEGORIAS[outra]["nucleo"]) + ".")
            partes.append(random.choice(FECHOS))
            partes.append(random.choice(PII) if random.random() < 0.15 else "")
            texto = _ruido("".join(partes).strip())
            lat = -23.55 + np.random.normal(0, 0.03)
            lng = -46.63 + np.random.normal(0, 0.03)
            ts = base + timedelta(minutes=random.randint(0, 60 * 24 * 60))
            linhas.append({"texto": texto, "categoria": cat, "urgente": int(urg), "bairro": bairro,
                           "lat": round(lat, 6), "lng": round(lng, 6), "criado_em": ts.isoformat()})
    random.shuffle(linhas)
    return linhas


# Relatos ESCRITOS MANUALMENTE (não passam pelo gerador) — avaliam generalização.
HOLDOUT = [
    ("Cuidado, quem desce a ladeira de moto pode cair, o chão tá todo aberto", "buraco_via"),
    ("Meu carro quebrou a suspensão num rombo no asfalto ontem à noite", "buraco_via"),
    ("Pavimento cedeu do lado do meio-fio e ta crescendo", "buraco_via"),
    ("Cratera na avenida principal, colocaram só um cone", "buraco_via"),
    ("Desde sexta a rua toda está no breu", "iluminacao"),
    ("Lampada do poste da esquina queimada, ta escuro demais", "iluminacao"),
    ("A praça virou ponto de assalto porque ninguém troca as lâmpadas", "iluminacao"),
    ("Luminária pendurada e apagada na frente do 230", "iluminacao"),
    ("Despejaram restos de obra e tijolos no canteiro", "lixo_entulho"),
    ("Coleta não passa e os sacos estão empilhados no portão", "lixo_entulho"),
    ("Terreno abandonado virou depósito de colchão velho", "lixo_entulho"),
    ("Mau cheiro forte de lixo acumulado atrás do mercado", "lixo_entulho"),
    ("Um eucalipto enorme tá tombando na direção das casas", "arvore_poda"),
    ("Galhos secos pendurados sobre o parquinho", "arvore_poda"),
    ("Árvore tombou com o temporal e fechou a rua", "arvore_poda"),
    ("Pedimos a poda faz meses, as folhas cobrem a fiação", "arvore_poda"),
    ("Qualquer chuvinha a rua vira rio", "alagamento_bueiro"),
    ("Boca de lobo tampada de folha e areia", "alagamento_bueiro"),
    ("A enxurrada entrou na garagem de novo", "alagamento_bueiro"),
    ("Grelha do bueiro afundou e a água não escoa", "alagamento_bueiro"),
    ("Minha mãe usa andador e não consegue subir o passeio", "calcada_acessibilidade"),
    ("Sem rampa na travessia, cadeira de rodas não passa", "calcada_acessibilidade"),
    ("O piso podotátil está solto e quebrado", "calcada_acessibilidade"),
    ("Calçada desnivelada, várias pessoas já tropeçaram", "calcada_acessibilidade"),
    ("O farol de pedestre ta queimado e ninguem consegue atravessar", "sinalizacao_semaforo"),
    ("Placa de proibido estacionar arrancada", "sinalizacao_semaforo"),
    ("Cruzamento sem faixa, carros passam voando", "sinalizacao_semaforo"),
    ("Sinaleiro amarelo piscando o dia inteiro", "sinalizacao_semaforo"),
]


# ---------------------------------------------------------------------------
# 2) Imagens sintéticas de asfalto (com gabarito de segmentação)
# ---------------------------------------------------------------------------
def gerar_imagem(idx: int, n_buracos: int) -> tuple[np.ndarray, np.ndarray]:
    h, w = 360, 480
    base = np.random.normal(120, 18, (h, w)).astype(np.float32)
    base = cv2.GaussianBlur(base, (3, 3), 0)
    # pedriscos claros
    for _ in range(900):
        x, y = random.randint(0, w - 1), random.randint(0, h - 1)
        cv2.circle(base, (x, y), random.randint(1, 2), float(random.randint(150, 190)), -1)
    # gradiente de iluminação (sol/sombra)
    gx = np.linspace(-20, 20, w, dtype=np.float32)[None, :]
    base += gx
    mask = np.zeros((h, w), np.uint8)
    for _ in range(n_buracos):
        cx, cy = random.randint(80, w - 80), random.randint(70, h - 70)
        ax, ay = random.randint(30, 90), random.randint(22, 60)
        ang = random.randint(0, 180)
        pts = cv2.ellipse2Poly((cx, cy), (ax, ay), ang, 0, 360, 15)
        pts = pts + np.random.randint(-8, 8, pts.shape)  # borda irregular
        cv2.fillPoly(mask, [pts.astype(np.int32)], 255)
    interior = np.random.normal(45, 12, (h, w)).astype(np.float32)
    m = cv2.GaussianBlur(mask.astype(np.float32) / 255, (9, 9), 0)
    img = base * (1 - m) + interior * m
    # faixa branca pintada (distrator)
    if idx % 2 == 0:
        cv2.rectangle(img, (0, h - 50), (w, h - 38), 230.0, -1)
    img = np.clip(img, 0, 255).astype(np.uint8)
    img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    img = cv2.add(img, np.array([0, 3, 6], np.uint8)[None, None, :].repeat(h, 0).repeat(w, 1))
    return img, mask


# ---------------------------------------------------------------------------
# 3) Sensores de nível de água em bueiros (ESP32 + HC-SR04 simulado)
# ---------------------------------------------------------------------------
SENSORES = [("BUE-001", "Vila Esperança", -23.561, -46.655), ("BUE-002", "Centro", -23.548, -46.636),
            ("BUE-003", "Jardim Primavera", -23.575, -46.612)]


def gerar_sensores(dias: int = 7) -> list[dict]:
    linhas = []
    inicio = datetime(2026, 10, 1)
    for sid, bairro, lat, lng in SENSORES:
        nivel = 8.0
        for minuto in range(0, dias * 24 * 60, 5):
            t = inicio + timedelta(minutes=minuto)
            chuva = 0.0
            # dois eventos de chuva forte por sensor; BUE-001 tem drenagem pior
            for ev in (2 * 24 * 60 + 17 * 60, 5 * 24 * 60 + 15 * 60):
                if ev <= minuto < ev + 90:
                    chuva = 35 + 15 * math.sin((minuto - ev) / 90 * math.pi)
            ganho = 0.9 if sid == "BUE-001" else 0.5
            nivel += chuva * ganho * 5 / 60 - (nivel - 8) * 0.04
            nivel += np.random.normal(0, 0.25)
            nivel = max(nivel, 5.0)
            linhas.append({"sensor_id": sid, "bairro": bairro, "lat": lat, "lng": lng,
                           "timestamp": t.isoformat(), "nivel_cm": round(nivel, 2),
                           "chuva_mm_h": round(chuva, 1), "temperatura_c": round(22 + 5 * math.sin(minuto / 1440 * 2 * math.pi) + np.random.normal(0, .3), 1)})
    return linhas


def main() -> None:
    DATA.mkdir(exist_ok=True)
    IMG_DIR.mkdir(exist_ok=True)

    relatos = gerar_relatos()
    with open(DATA / "solicitacoes_demo.csv", "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=list(relatos[0].keys()))
        wr.writeheader()
        wr.writerows(relatos)

    with open(DATA / "holdout_manual.csv", "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(["texto", "categoria"])
        wr.writerows(HOLDOUT)

    meta = []
    for i in range(12):
        n = [0, 1, 1, 2, 3][i % 5]
        img, mask = gerar_imagem(i, n)
        cv2.imwrite(str(IMG_DIR / f"asfalto_{i:02d}.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 90])
        cv2.imwrite(str(IMG_DIR / f"asfalto_{i:02d}_mask.png"), mask)
        meta.append({"arquivo": f"asfalto_{i:02d}.jpg", "n_buracos": n,
                     "area_danificada_pct": round(float((mask > 0).mean() * 100), 2)})
    (IMG_DIR / "gabarito.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")

    sens = gerar_sensores()
    with open(DATA / "sensores_demo.csv", "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=list(sens[0].keys()))
        wr.writeheader()
        wr.writerows(sens)

    print(f"relatos: {len(relatos)} | holdout: {len(HOLDOUT)} | imagens: {len(meta)} | leituras: {len(sens)}")


if __name__ == "__main__":
    main()
