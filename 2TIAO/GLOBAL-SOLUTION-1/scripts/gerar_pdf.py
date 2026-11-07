"""
Gera docs/GS_2026-2_ZelaCidade.pdf seguindo as normas da ABNT
(NBR 14724 — trabalhos acadêmicos; NBR 6023 — referências; NBR 6024 — numeração
progressiva; NBR 6027 — sumário; NBR 10520 — citações).

- A4, margens: superior e esquerda 3 cm; inferior e direita 2 cm.
- Arial 12 pt no texto; 10 pt em legendas, fontes, tabelas, códigos e nota da folha de rosto.
- Entrelinhas 1,5 no texto; simples em legendas, tabelas, códigos e referências.
- Parágrafos justificados com recuo de 1,25 cm na primeira linha.
- Seções primárias em nova página, numeradas, CAIXA ALTA e negrito.
- Paginação no canto superior direito (2 cm da borda), contada a partir da folha
  de rosto e exibida a partir da Introdução.
- Ilustrações e tabelas com título acima e fonte abaixo.
- Os códigos são extraídos dos arquivos-fonte como texto (não imagem).

Uso: python scripts/gerar_pdf.py
"""
import html
import inspect
import io
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PIL import Image  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402
from pypdf import PdfReader, PdfWriter  # noqa: E402
from reportlab.lib.units import cm  # noqa: E402
from reportlab.pdfgen import canvas  # noqa: E402

from src.backend import app as app_mod, auth, governanca, nlp, priorizacao, quantico_qubo, rpa_bot, visao  # noqa: E402
from src.iot import anomalia  # noqa: E402

# ------------------------------------------------------------------ DADOS DA ENTREGA
GRUPO = "Sinapse Urbana"
TURMA = "2TIAOR-2026"
CURSO = "Graduação em Inteligência Artificial"
INTEGRANTES = [("João Pedro Santos Azevedo", "RM566701"), ("Miriã Leal Mantovani", "RM567811")]  # ordem alfabética
TUTOR = "Leonardo Ruiz Orabona"
COORDENADOR = "André Godoi Chiovato"
LINK_VIDEO = "https://www.youtube.com/watch?v=tYKoKnDe_Nc"
LINK_GITHUB = "https://github.com/joaostazevedo172/zelacidade"
LINK_VERCEL = "https://zelacidade.vercel.app"
LOCAL, ANO = "São Paulo", "2026"
ACESSO = "7 nov. 2026"
# ------------------------------------------------------------------------------------

M = json.loads((ROOT / "docs" / "metricas.json").read_text(encoding="utf-8"))
IMG = ROOT / "docs" / "img"
FONTE_AUTORES = f"Fonte: elaborado pelos autores ({ANO})."

# recortes das capturas altas para caber na página
_painel = Image.open(IMG / "04_painel_gestor.png")
_painel.crop((0, 0, _painel.width, min(_painel.height, int(_painel.width * 1.05)))).save(IMG / "pdf_painel_topo.png")

_n = {"Figura": 0, "Tabela": 0, "Quadro": 0, "Código": 0}


def _num(tipo):
    _n[tipo] += 1
    return f"{tipo} {_n[tipo]}"


def fig(arquivo, titulo, largura="100%", fonte=FONTE_AUTORES):
    return (f'<figure class="ilus"><figcaption>{_num("Figura")} – {titulo}</figcaption>'
            f'<img src="{(IMG / arquivo).as_uri()}" style="max-width:{largura}"><p class="fonte">{fonte}</p></figure>')


def tabela(tipo, titulo, cabecalho, linhas, fonte=FONTE_AUTORES, nota=""):
    th = "".join(f"<th>{c}</th>" for c in cabecalho)
    tr = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in l) + "</tr>" for l in linhas)
    nota = f'<p class="fonte">Nota: {nota}</p>' if nota else ""
    return (f'<figure class="tab {tipo.lower()}"><figcaption>{_num(tipo)} – {titulo}</figcaption>'
            f'<table><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table><p class="fonte">{fonte}</p>{nota}</figure>')


def codigo(obj_or_text, titulo, arquivo, max_linhas=55):
    src = obj_or_text if isinstance(obj_or_text, str) else inspect.getsource(obj_or_text)
    linhas = src.rstrip().splitlines()
    if len(linhas) > max_linhas:
        linhas = linhas[:max_linhas] + ["    # ... (trecho abreviado; ver o arquivo completo no repositório)"]
    return (f'<figure class="cod"><figcaption>{_num("Código")} – {titulo}</figcaption>'
            f'<pre>{html.escape(chr(10).join(linhas))}</pre><p class="fonte">Fonte: elaborado pelos autores ({ANO}), arquivo <span class="mono">{arquivo}</span>.</p></figure>')


def pre(texto, titulo, fonte):
    return (f'<figure class="cod"><figcaption>{_num("Quadro")} – {titulo}</figcaption>'
            f'<pre>{html.escape(texto)}</pre><p class="fonte">{fonte}</p></figure>')


def br(x, d=1):
    return f"{x:.{d}f}".replace(".", ",")


def pct(x):
    return br(x * 100) + "%"


# ------------------------------------------------------------------ dados para o texto
nlp_m, vis_m, iot_m = M["nlp"], M["visao"], M["iot_avaliacao"]
fw = (ROOT / "src/iot/esp32_wokwi/sketch.ino").read_text(encoding="utf-8")
loop_fw = fw[fw.index("void loop()"):]
pytest_txt = (ROOT / "docs/evidencias/evidencia_testes_pytest.txt").read_text(encoding="utf-8")
pytest_txt = "\n".join(l for l in pytest_txt.splitlines() if "PASSED" in l or "passed" in l)
ponte_txt = "\n".join((ROOT / "docs/evidencias/evidencia_ponte_mqtt.log").read_text(encoding="utf-8").splitlines()[18:38])
oficio_txt = "\n".join((ROOT / "docs/evidencias/oficio_drenagem_exemplo.txt").read_text(encoding="utf-8").splitlines()[:12])
rpa_res = json.loads((ROOT / "docs/evidencias/rpa_resumo_exemplo.json").read_text(encoding="utf-8"))

autores_capa = "".join(f"<p>{n.upper()}</p>" for n, _ in INTEGRANTES)
autores_rosto = "".join(f"<p>{n.upper()} – {rm}</p>" for n, rm in INTEGRANTES)

# Sumário: (nível, título, id) — páginas preenchidas na segunda passagem
SUMARIO = [
    (1, "1 INTRODUÇÃO", "s1"), (2, "1.1 PROBLEMA E CONTEXTO", "s11"), (2, "1.2 PÚBLICO BENEFICIADO", "s12"),
    (2, "1.3 OBJETIVO", "s13"), (2, "1.4 OBJETIVOS DE DESENVOLVIMENTO SUSTENTÁVEL", "s14"),
    (1, "2 DESENVOLVIMENTO", "s2"), (2, "2.1 FUNCIONAMENTO E ARQUITETURA", "s21"),
    (2, "2.2 TECNOLOGIAS UTILIZADAS E JUSTIFICATIVA", "s22"), (2, "2.3 ORIGEM E TRATAMENTO DOS DADOS", "s23"),
    (2, "2.4 CÓDIGOS PRINCIPAIS", "s24"), (2, "2.5 GOVERNANÇA E PROTEÇÃO DE DADOS", "s25"),
    (1, "3 RESULTADOS OBTIDOS", "s3"), (2, "3.1 PROCESSAMENTO DE LINGUAGEM NATURAL", "s31"),
    (2, "3.2 VISÃO COMPUTACIONAL", "s32"), (2, "3.3 IOT, AUTOENCODER E NEURÔNIO LIF", "s33"),
    (2, "3.4 AUTOMAÇÃO RPA", "s34"), (2, "3.5 TELAS DO PROTÓTIPO", "s35"), (2, "3.6 TESTES AUTOMATIZADOS", "s36"),
    (2, "3.7 MEDIÇÃO DE IMPACTO", "s37"),
    (1, "4 CONCLUSÕES", "s4"), (2, "4.1 LIMITAÇÕES", "s41"), (2, "4.2 PRÓXIMOS PASSOS", "s42"),
    (0, "REFERÊNCIAS", "ref"), (0, "APÊNDICE A – LINKS DA ENTREGA", "apA"),
]
TIT = {i: t for _, t, i in SUMARIO}


def h1(i):
    return f'<h1 id="{i}">{TIT[i]}</h1>'


def h2(i):
    return f'<h2 id="{i}">{TIT[i]}</h2>'


def h3(t):
    return f"<h3>{t}</h3>"


def links_tabela(apendice=False):
    linhas = [
        ["Vídeo demonstrativo (YouTube, não listado)", f'<a href="{LINK_VIDEO}">{LINK_VIDEO}</a>'],
        ["Repositório GitHub privado, compartilhado com a conta fiap-tutoria", f'<a href="{LINK_GITHUB}">{LINK_GITHUB}</a>'],
        ["Pasta da entrega no repositório (com instruções de execução no README.md)", "2TIAO/GLOBAL-SOLUTION-1/"],
        ["Demonstração online (Vercel): app do cidadão, painel e privacidade", f'<a href="{LINK_VERCEL}">{LINK_VERCEL}</a>'],
        ["Documentação interativa da API", f'<a href="{LINK_VERCEL}/docs">{LINK_VERCEL}/docs</a>']]
    if apendice:
        return tabela("Quadro", "Links para a correção", ["Item", "Endereço"], linhas)
    corpo = "".join(f"<tr><td>{a}</td><td>{b}</td></tr>" for a, b in linhas)  # pré-textual: sem numeração
    return f'<figure class="tab quadro"><table><thead><tr><th>Item</th><th>Endereço</th></tr></thead><tbody>{corpo}</tbody></table></figure>' 


def montar_html(paginas: dict) -> str:
    for k in _n:
        _n[k] = 0
    links_q = links_tabela()
    sumario = "".join(
        f'<div class="sum n{n}"><span class="t">{t}</span><span class="pg">{paginas.get(i, "")}</span></div>'
        for n, t, i in SUMARIO)

    q_ods = tabela("Quadro", "ODS relacionados e contribuição do ZelaCidade", ["ODS", "Metas", "Contribuição"], [
        ["11 – Cidades e comunidades sustentáveis", "11.2, 11.5, 11.7", "Prioriza calçadas e acessibilidade; alerta de alagamento de 35 a 70 min antes do nível crítico (simulação); espaços públicos mais seguros (iluminação e sinalização)."],
        ["9 – Indústria, inovação e infraestrutura", "9.1", "Manutenção da infraestrutura orientada por dados e evidências (foto, sensor, relatos agrupados)."],
        ["16 – Paz, justiça e instituições eficazes", "16.6, 16.7", "Protocolo e acompanhamento público, trilha de auditoria, prazos (SLA) e decisões da IA explicadas e revisáveis."]],
        fonte=f"Fonte: elaborado pelos autores ({ANO}), com base em Nações Unidas Brasil ([s. d.]).")

    q_tec = tabela("Quadro", "Disciplinas, aplicação no projeto e justificativa", ["Disciplina", "Aplicação", "Justificativa"], [
        ["Busca de dados e APIs REST", "API própria em FastAPI (documentação Swagger em /docs) e consumo da API Open-Meteo", "O padrão REST integra app, robô, sensores e painel; a chuva prevista altera o risco de um bueiro entupido."],
        ["RPA e BPM", "Robô em Python que opera a API como um atendente; processo modelado (Figura 2)", "Elimina a triagem e o encaminhamento manuais, a etapa mais lenta do fluxo atual."],
        ["Front-end (React + Vite)", "App do cidadão e painel do gestor, com design system próprio", "Componentes reutilizáveis, interface responsiva e uma só base para cidadão e gestor."],
        ["Processamento de linguagem natural", "Pré-processamento, TF-IDF de palavras e caracteres, regressão logística, léxico de urgência, similaridade de cosseno", "Modelo explicável, rápido, que roda sem internet e não envia dados do cidadão a terceiros."],
        ["IA generativa e redes neurais", "Autoencoder (mesma família dos VAEs) para anomalias no sensor; resposta em linguagem natural por modelo de texto", "Detecta o comportamento fora do normal sem exemplos rotulados de enchente; a resposta por modelo é auditável."],
        ["Visão computacional", "Laplaciano, CLAHE, filtro bilateral, limiarização de Otsu, morfologia, contornos, Haar Cascade", "Estima a gravidade do buraco pela foto e protege a privacidade de quem aparece nela."],
        ["IoT, MQTT e Node-RED", "Firmware ESP32 (Wokwi), simulador, ponte MQTT e fluxo Node-RED", "O MQTT é leve e tolera conexões instáveis, cenário comum de sensores urbanos."],
        ["Governança de IA e de dados", "Mascaramento de dados pessoais, pseudonimização, consentimento, retenção, auditoria e revisão humana", "Atende à LGPD (arts. 6.º, 9.º, 18 e 20) e gera confiança do cidadão."],
        ["Computação neuromórfica", "Neurônio Leaky Integrate-and-Fire simulado em software", "Processamento por eventos: o sensor só comunica uma subida sustentada, economizando energia e rede."],
        ["Computação quântica", "Formulação QUBO da alocação de equipes, resolvida classicamente", "Mostra como o problema seria levado a um annealer ou ao QAOA; é exploratória e não interfere nas decisões."]])

    q_dados = tabela("Quadro", "Origem, tratamento e limitações das bases de dados", ["Base", "Origem", "Tratamento", "Limitações"], [
        ["solicitacoes_demo.csv (1.400 relatos)", "Sintética: gerador com 7 categorias inspiradas nos serviços do SP156, escrita informal, 10% com dois problemas e 15% com dados pessoais fictícios", "Normalização, remoção de stopwords e gírias, TF-IDF; divisão estratificada 80/20", "Vocabulário limitado, o que deixa o teste otimista"],
        ["holdout_manual.csv (28 relatos)", "Escrita pelos autores, sem o gerador", "Apenas avaliação", "Amostra pequena"],
        ["imagens_demo/ (12 imagens)", "Sintética: textura de asfalto com 0 a 3 buracos e máscara-gabarito", "Redimensionamento, recodificação JPEG (remove EXIF), segmentação", "Não substitui fotos reais"],
        ["sensores_demo.csv (6.048 leituras)", "Simulada: modelo físico simples de chuva e drenagem, com ruído e 2 eventos de chuva forte", "Janelas de 1 h normalizadas; treino só com tempo seco", "Não representa entupimento progressivo nem falha de sensor"],
        ["Open-Meteo", "API pública real de previsão do tempo", "Soma da chuva prevista em 24 h, cache de 30 min", "Sem internet, usa o modo offline identificado na resposta"]])

    t_nlp = tabela("Tabela", "Desempenho do classificador de texto", ["Métrica", "Valor"], [
        [f"Acurácia no teste sintético (n = {nlp_m['n_teste']})", pct(nlp_m['acuracia_teste'])],
        ["F1-macro no teste sintético", br(nlp_m['f1_macro_teste'], 3)],
        ["Acurácia no holdout escrito à mão (n = 28)", pct(nlp_m['acuracia_holdout_manual'])],
        ["F1-macro no holdout escrito à mão", br(nlp_m['f1_macro_holdout_manual'], 3)]],
        nota="bases de demonstração descritas no Quadro 3.")
    t_vis = tabela("Tabela", "Segmentação de buracos nas imagens com gabarito",
                   ["Imagem", "Buracos reais", "Regiões detectadas", "Área real (%)", "Área detectada (%)", "IoU"],
                   [[l["arquivo"], l["buracos_reais"], l["regioes_detectadas"], br(l["area_real_pct"], 2), br(l["area_detectada_pct"], 2), br(l["iou"], 3)] for l in vis_m["imagens"]],
                   nota="imagens sintéticas.")
    t_iot = tabela("Tabela", "Neurônio LIF comparado a um limiar simples de subida",
                   ["Sensor", "Nível máx. (cm)", "Falsos disparos, limiar simples", "Falsos disparos, LIF", "Spikes LIF na chuva", "Antecedência até 30 cm"],
                   [[k, br(v["nivel_max_cm"]), v["falsos_disparos_tempo_seco_ingenuo"], v["falsos_disparos_tempo_seco_LIF"], v["spikes_durante_chuva_LIF"], f"{v['antecedencia_spike_ate_nivel_critico_min']} min"] for k, v in iot_m.items()],
                   nota="dados simulados; falso disparo = disparo em tempo seco.")
    q_lgpd = tabela("Quadro", "Princípios da LGPD e sua implementação", ["Princípio", "Implementação"], [
        ["Minimização e finalidade", "O texto público é guardado com CPF, telefone, e-mail e placa substituídos por marcadores; a coordenada é a do problema."],
        ["Consentimento", "O contato só é guardado com consentimento, pseudonimizado (HMAC-SHA256) e cifrado (cifra demonstrativa)."],
        ["Retenção", "O contato expira 90 dias após o prazo; o robô RPA apaga e registra o expurgo na auditoria."],
        ["Segurança da imagem", "A recodificação JPEG remove EXIF/GPS e os rostos são desfocados antes de salvar."],
        ["Revisão de decisão automatizada (art. 20)", "O gestor pode reclassificar; a ação fica registrada como RECLASSIFICADA_HUMANO."],
        ["Controle de acesso", "A fila completa, a troca de status e a revisão da IA exigem login do gestor: senha guardada como hash PBKDF2, token assinado (HMAC-SHA256) com validade de 8 h e limite de 5 tentativas por minuto. O cidadão acompanha o próprio pedido só com o protocolo."],
        ["Transparência", "Página Privacidade e endpoint /api/transparencia; a API nunca devolve dados de contato."],
        ["Qualidade dos dados", "Validação de tamanho do texto, coordenadas no território nacional, tipo e tamanho do arquivo e nitidez da foto."]])
    q_imp = lambda: tabela("Quadro", "Indicadores de impacto", ["Indicador", "Como é medido", "ODS", "Valor no banco de demonstração"], [
        ["Tempo médio de resolução", "Conclusão menos abertura", "11, 16", "99,6 h"],
        ["Concluídas no prazo", "Conclusão até o prazo do SLA", "16.6", "82,5%"],
        ["Retrabalho evitado", "Percentual de relatos agrupados como duplicados", "16.6", "9,2%"],
        ["Antecedência dos alertas", "Spike LIF até o nível de 30 cm", "11.5", "35 a 70 min"],
        ["Proteção de dados", "Relatos com dados pessoais ocultados e contatos apagados", "16", "20 relatos"],
        ["Qualidade da IA", "Taxa de reclassificação pelo gestor", "16.7", "Depende de uso real"],
        ["Acessibilidade", "Tempo de resolução de calçadas comparado à média", "11.2", "Depende de uso real"]],
        nota="os status e as datas de conclusão do banco de demonstração foram sorteados para demonstrar o cálculo; não são resultados de impacto.")

    return f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><style>
@page {{ size: A4; margin: 3cm 2cm 2cm 3cm; }}
* {{ box-sizing: border-box; }}
body {{ margin: 0; font-family: Arial, 'Liberation Sans', sans-serif; font-size: 12pt; line-height: 1.5; color: #000; }}
p {{ margin: 0; text-align: justify; text-indent: 1.25cm; }}
.sem-recuo, .sem-recuo p {{ text-indent: 0; }}
h1 {{ font-size: 12pt; font-weight: bold; text-transform: uppercase; margin: 0 0 18pt; page-break-before: always; text-align: left; }}
h1.centro {{ text-align: center; }}
h2 {{ font-size: 12pt; font-weight: normal; text-transform: uppercase; margin: 18pt 0 18pt; page-break-after: avoid; }}
h3 {{ font-size: 12pt; font-weight: bold; margin: 18pt 0 12pt; page-break-after: avoid; }}
ul, ol {{ margin: 0 0 0 1.25cm; padding-left: 0.6cm; }}
li {{ text-align: justify; }}
a {{ color: #000; text-decoration: none; }}
.mono {{ font-family: 'Liberation Mono', 'Courier New', monospace; font-size: 10pt; }}
/* ilustrações, tabelas e quadros: título acima, fonte abaixo, 10 pt, espaço simples */
figure {{ margin: 18pt 0; page-break-inside: avoid; text-align: center; }}
figcaption {{ font-size: 10pt; line-height: 1.0; text-align: center; margin-bottom: 6pt; }}
.fonte {{ font-size: 10pt; line-height: 1.0; text-indent: 0; text-align: left; margin-top: 6pt; }}
figure.ilus img {{ max-height: 15cm; }}
table {{ width: 100%; border-collapse: collapse; font-size: 10pt; line-height: 1.0; text-align: left; }}
th, td {{ padding: 4pt 5pt; vertical-align: top; text-align: left; }}
th {{ font-weight: bold; }}
figure.quadro th, figure.quadro td {{ border: 0.75pt solid #000; }}
figure.tabela table {{ border-top: 1pt solid #000; border-bottom: 1pt solid #000; }}
figure.tabela thead th {{ border-bottom: 0.75pt solid #000; }}
figure.tabela td, figure.tabela th {{ text-align: center; }}
figure.tabela td:first-child, figure.tabela th:first-child {{ text-align: left; }}
figure.cod pre {{ text-align: left; font-family: 'Liberation Mono', 'Courier New', monospace; font-size: 8.5pt; line-height: 1.15;
  border: 0.75pt solid #000; padding: 6pt 8pt; margin: 0; white-space: pre-wrap; word-break: break-word; }}
figure.cod {{ page-break-inside: auto; }}
/* elementos pré-textuais */
.capa, .rosto {{ height: 24.6cm; display: flex; flex-direction: column; justify-content: space-between; text-align: center; page-break-after: always; }}
.capa p, .rosto p {{ text-indent: 0; text-align: center; font-weight: bold; text-transform: uppercase; }}
.titulo {{ font-size: 12pt; font-weight: bold; }}
.natureza {{ margin-left: 8cm; text-align: justify !important; font-weight: normal !important; text-transform: none !important; font-size: 10pt; line-height: 1.0; }}
.resumo p {{ text-indent: 0; line-height: 1.0; }}
.resumo .pc {{ margin-top: 12pt; }}
.sum {{ display: flex; align-items: baseline; gap: 4pt; line-height: 1.5; }}
.sum .t {{ flex: 1; display: flex; overflow: hidden; white-space: nowrap; }}
.sum .t::after {{ content: ''; flex: 1; border-bottom: 1pt dotted #000; margin: 0 3pt 3pt; }}
.sum .pg {{ min-width: 1.4em; text-align: right; }}
.sum.n1 {{ font-weight: bold; }}
.sum.n0 {{ font-weight: bold; }}
.refs p {{ text-indent: 0; text-align: left; line-height: 1.0; margin-bottom: 12pt; }}
</style></head><body>

<section class="capa">
  <div><p>FIAP – FACULDADE DE INFORMÁTICA E ADMINISTRAÇÃO PAULISTA</p><p>{CURSO.upper()}</p><p>TURMA {TURMA}</p></div>
  <div>{autores_capa}</div>
  <div><p class="titulo">ZELACIDADE: TRIAGEM INTELIGENTE DE PROBLEMAS URBANOS</p>
       <p style="font-weight:normal;text-transform:none">Global Solution 2026.2 – CitizenTech · Grupo {GRUPO}</p></div>
  <div><p>{LOCAL.upper()}</p><p>{ANO}</p></div>
</section>

<section class="rosto">
  <div>{autores_rosto}</div>
  <div><p class="titulo">ZELACIDADE: TRIAGEM INTELIGENTE DE PROBLEMAS URBANOS</p></div>
  <div><p class="natureza">Trabalho apresentado à FIAP – Faculdade de Informática e Administração Paulista como Global Solution 2026.2 (CitizenTech) do curso de {CURSO}, 2.º ano, turma {TURMA}, grupo {GRUPO}.<br><br>Tutor: {TUTOR}.<br>Coordenador: {COORDENADOR}.</p></div>
  <div><p>{LOCAL.upper()}</p><p>{ANO}</p></div>
</section>

<section class="resumo" style="page-break-after: always">
  <h1 class="centro" style="page-break-before: avoid">RESUMO</h1>
  <p>Este trabalho apresenta o ZelaCidade, prova de conceito de triagem inteligente de solicitações de zeladoria urbana. O cidadão descreve o problema em linguagem natural, com foto opcional, e o sistema oculta dados pessoais, classifica a categoria e a urgência com processamento de linguagem natural, avalia a gravidade da foto com visão computacional, agrupa relatos repetidos, calcula uma prioridade explicável e encaminha a solicitação ao órgão responsável por meio de um robô de automação. Sensores em bueiros (ESP32 e MQTT) usam um autoencoder e um neurônio Leaky Integrate-and-Fire para abrir chamados antes do alagamento. Com bases de demonstração identificadas como tais, o classificador obteve {pct(nlp_m['acuracia_holdout_manual'])} de acurácia em relatos escritos à mão, a segmentação de buracos alcançou IoU médio de {br(vis_m['iou_medio'], 2)} e o neurônio LIF não gerou disparos falsos em tempo seco, antecipando o nível crítico em 35 a 70 minutos. A solução contribui para os ODS 11, 9 e 16.</p>
  <p class="pc"><b>Palavras-chave:</b> zeladoria urbana; processamento de linguagem natural; visão computacional; Internet das Coisas; LGPD.</p>
</section>

<section style="page-break-after: always">
  <h1 class="centro" style="page-break-before: avoid">SUMÁRIO</h1>
  {sumario}
</section>

<section class="links-pre" style="page-break-after: always">
  <h1 class="centro" style="page-break-before: avoid">LINKS DA ENTREGA</h1>
  {links_q}
  <p class="sem-recuo" style="margin-top: 18pt">Acesso de demonstração à área do gestor: usuário <b>gestor</b> e senha <b>zelacidade2026</b>.</p>
</section>

{h1("s1")}
{h2("s11")}
<p>A zeladoria urbana (tapa-buraco, iluminação pública, limpeza, poda de árvores, drenagem, calçadas e sinalização) é o serviço público que o cidadão mais percebe no dia a dia. Em São Paulo, a central SP156 recebe cerca de 30 mil ligações e 15 mil mensagens por dia, e tapa-buraco e poda estão entre os pedidos mais frequentes (PREFEITURA DE SÃO PAULO, 2022). Em 2017, a cidade chegou a acumular cerca de 250 mil solicitações de zeladoria pendentes (PREFEITURA DE SÃO PAULO, 2021). Em dias de chuva forte, o Centro de Gerenciamento de Emergências registra dezenas de pontos de alagamento, muitos ligados a bueiros entupidos (CNN BRASIL, [s. d.]).</p>
<p>Analisando o fluxo atual, identificaram-se quatro dores: a barreira de entrada, pois o cidadão precisa escolher o serviço certo em uma lista longa; a duplicidade, já que vários vizinhos relatam o mesmo buraco e cada relato vira um chamado; a fila sem critério de risco, em que um bueiro entupido antes de uma tempestade espera como uma lixeira quebrada; e a falta de retorno ao cidadão.</p>
{h2("s12")}
<p>São beneficiados os cidadãos, principalmente pedestres, pessoas com deficiência, idosos e moradores de áreas sujeitas a alagamento; os gestores e as equipes de subprefeituras e secretarias, que passam a receber uma fila priorizada, sem duplicados e com evidências; e a sociedade, que ganha indicadores públicos de prazo e transparência sobre o uso de dados pessoais.</p>
{h2("s13")}
<p>O objetivo é construir uma prova de conceito em que o cidadão relata um problema em linguagem natural e o sistema, de forma explicável e em conformidade com a Lei Geral de Proteção de Dados Pessoais (BRASIL, 2018), classifica o problema, identifica o órgão responsável, agrupa relatos repetidos, calcula uma prioridade baseada em risco, responde com protocolo e prazo e encaminha automaticamente. Sensores IoT em bueiros antecipam alagamentos e abrem chamados sem intervenção humana.</p>
{h2("s14")}
<p>O problema relaciona-se aos Objetivos de Desenvolvimento Sustentável 11, 9 e 16 (NAÇÕES UNIDAS BRASIL, [s. d.]), conforme o Quadro 1.</p>
{q_ods}

{h1("s2")}
{h2("s21")}
<p>No fluxo do cidadão, o app React envia o relato à API, que oculta os dados pessoais, aplica o modelo de linguagem (categoria e urgência), analisa a foto, procura duplicados em até 200 m, consulta a previsão de chuva, calcula o escore de prioridade, o prazo e o órgão e devolve o protocolo com uma resposta. No fluxo IoT, um ESP32 com sensor ultrassônico na tampa do bueiro publica o nível da água via MQTT; uma ponte em Python aplica o autoencoder e o neurônio LIF e, em caso de alerta, a API abre uma solicitação automática. No back-office, um robô RPA executado a cada 15 minutos gera ofícios e e-mails por órgão, escala prazos vencidos e apaga contatos após a retenção. A Figura 1 apresenta a arquitetura.</p>
{fig("arquitetura.png", "Arquitetura do ZelaCidade")}
{h2("s22")}
<p>O Quadro 2 relaciona as disciplinas estudadas até a Fase 3 do segundo ano, sua aplicação no projeto e a justificativa de cada escolha. A Figura 2 apresenta o processo de atendimento proposto.</p>
{q_tec}
{fig("processo.png", "Processo de atendimento proposto (BPM)", "70%")}
{h2("s23")}
<p>Todas as bases usadas nos testes são de demonstração, geradas pelo script <span class="mono">scripts/gerar_dados_demo.py</span>, exceto a API Open-Meteo, que é real (OPEN-METEO, [s. d.]). O Quadro 3 resume a origem, o tratamento e as limitações de cada base.</p>
{q_dados}
{h2("s24")}
<p>Os trechos a seguir foram extraídos diretamente dos arquivos-fonte do repositório. O pré-processamento normaliza a escrita informal do cidadão; a representação combina TF-IDF de palavras e de caracteres, que tolera erros de digitação; e a classificação usa regressão logística (PEDREGOSA et al., 2011).</p>
{h3("2.4.1 Processamento de linguagem natural")}
{codigo(nlp.preprocessar, "Pré-processamento do texto", "src/backend/nlp.py")}
{codigo(nlp.construir_pipeline, "Representação TF-IDF e classificador", "src/backend/nlp.py")}
{codigo(nlp.calcular_urgencia, "Cálculo de urgência por léxico de risco", "src/backend/nlp.py")}
<p>A detecção de duplicados combina geografia e texto: relatos abertos da mesma categoria em até 200 m são comparados pela similaridade de cosseno entre vetores TF-IDF.</p>
{codigo(app_mod.buscar_duplicados, "Busca de relatos duplicados", "src/backend/app.py")}
{h3("2.4.2 Visão computacional")}
<p>A segmentação utiliza operações clássicas da biblioteca OpenCV (BRADSKI, 2000): equalização adaptativa, filtro bilateral, correção de iluminação, limiarização de Otsu e morfologia.</p>
{codigo(visao.segmentar_buracos, "Segmentação de áreas danificadas", "src/backend/visao.py")}
{codigo(visao.anonimizar_rostos, "Desfoque de rostos", "src/backend/visao.py")}
{h3("2.4.3 Governança e priorização")}
{codigo(governanca.mascarar_pii, "Mascaramento de dados pessoais", "src/backend/governanca.py")}
{codigo(priorizacao.calcular_prioridade, "Escore explicável, prazo e órgão", "src/backend/priorizacao.py")}
{h3("2.4.4 IoT, autoencoder e neurônio LIF")}
{codigo(loop_fw, "Laço principal do ESP32 (C++/Arduino)", "src/iot/esp32_wokwi/sketch.ino", 45)}
{codigo(anomalia.NeuronioLIF, "Neurônio Leaky Integrate-and-Fire", "src/iot/anomalia.py")}
{codigo(anomalia.DetectorSensor.processar, "Autoencoder, LIF e regra de alerta", "src/iot/anomalia.py")}
{h3("2.4.5 Automação RPA")}
{codigo(rpa_bot.executar, "Rotina do robô", "src/backend/rpa_bot.py", 48)}
{h3("2.4.6 Fundamentos de computação quântica")}
<p>A alocação de equipes foi formulada como QUBO, formato aceito por annealers quânticos e pelo QAOA. Trata-se de exploração: a matriz é resolvida por força bruta clássica e não interfere nas decisões do sistema.</p>
{codigo(quantico_qubo.montar_qubo, "Montagem da matriz QUBO", "src/backend/quantico_qubo.py")}
{h2("s25")}
<p>O Quadro 4 apresenta como os princípios da LGPD (BRASIL, 2018) foram implementados. A área do gestor é protegida por login, conforme o Código a seguir.</p>
{q_lgpd}
{codigo(auth.login, "Login do gestor com limite de tentativas", "src/backend/auth.py")}
{codigo(auth.validar_token, "Validação do token assinado", "src/backend/auth.py")}

{h1("s3")}
<p>Todos os resultados a seguir foram executados e medidos pela equipe sobre as bases de demonstração descritas no Quadro 3 e podem ser reproduzidos com <span class="mono">python scripts/avaliar_modelos.py</span>.</p>
{h2("s31")}
<p>A Tabela 1 resume o desempenho do classificador. O resultado no teste sintético é otimista, pois o gerador usa vocabulário limitado; o holdout escrito à mão é a melhor estimativa de uso real. Os dois erros no holdout foram “Pavimento cedeu do lado do meio-fio” (classificado como calçada) e “Qualquer chuvinha a rua vira rio” (classificado como buraco), o que mostra o limite do vocabulário sintético. A Figura 3 apresenta as matrizes de confusão.</p>
{t_nlp}
{fig("nlp_matriz_confusao.png", "Matrizes de confusão do classificador")}
{h2("s32")}
<p>A segmentação atingiu IoU médio de {br(vis_m['iou_medio'], 3)} e acertou a presença de buraco em {int(vis_m['acerto_presenca_buraco'] * 12)} das 12 imagens (Tabela 2). O pior caso (asfalto_04, buracos grandes e sobrepostos) teve IoU de 0,539, pois a limiarização de Otsu subestima áreas muito grandes (Figura 4).</p>
{t_vis}
{fig("visao_segmentacao.png", "Imagem original, contorno detectado e gabarito", "85%")}
{h2("s33")}
<p>O autoencoder 12-6-3-6-12 foi treinado com {str(M['iot_autoencoder']['n_janelas_treino'])[:-3]}.{str(M['iot_autoencoder']['n_janelas_treino'])[-3:]} janelas de tempo seco, com limiar no percentil 99,5 do erro de reconstrução. O neurônio LIF foi comparado a um limiar simples (subida maior que 0,6 cm em 5 min), como mostra a Tabela 3, e o comportamento no evento de chuva aparece na Figura 5. O Quadro 5 traz o registro do teste ponta a ponta com MQTT real (Mosquitto, simulador, ponte e API).</p>
{t_iot}
{fig("iot_lif_autoencoder.png", "Nível da água, spikes do neurônio LIF e erro do autoencoder", "92%")}
{pre(ponte_txt, "Registro da ponte MQTT abrindo solicitações automáticas", f"Fonte: elaborado pelos autores ({ANO}), arquivo docs/evidencias/evidencia_ponte_mqtt.log.")}
{h2("s34")}
<p>Executado sobre o banco de demonstração, o robô encaminhou {rpa_res['encaminhadas']} solicitações, gerou {rpa_res['oficios_gerados']} ofícios (um por órgão) e escalou as solicitações com prazo vencido. O Quadro 6 mostra o início do ofício gerado para Drenagem, em que a solicitação do sensor aparece em primeiro lugar.</p>
{pre(oficio_txt, "Ofício gerado automaticamente pelo robô RPA", f"Fonte: elaborado pelos autores ({ANO}), arquivo docs/evidencias/oficio_drenagem_exemplo.txt.")}
{h2("s35")}
<p>As Figuras 6 a 11 apresentam as telas do protótipo em funcionamento. A demonstração online está disponível no endereço indicado no Apêndice A.</p>
{fig("01_relatar_previa_ia.png", "Relato com prévia da IA e aviso de dados pessoais", "72%")}
{fig("02_resultado_protocolo.png", "Protocolo, prioridade explicada, CPF removido e análise da foto", "72%")}
{fig("03_acompanhar.png", "Acompanhamento com etapas e trilha de auditoria", "72%")}
{fig("08_login_gestor.png", "Login da área restrita do gestor", "72%")}
{fig("pdf_painel_topo.png", "Painel do gestor com indicadores e gráficos", "72%")}
{fig("05_fila_iot.png", "Fila de atendimento com as solicitações geradas por sensores no topo", "100%")}
{h2("s36")}
<p>Os 27 testes automatizados (pytest) cobrem NLP, LGPD, validação, priorização, duplicados, visão, upload inválido, LIF, autoencoder, abertura de solicitação por IoT, robô RPA (inclusive prazo vencido), revisão humana, indicadores, QUBO e o login do gestor (acesso negado sem token, senha guardada como hash e limite de tentativas). Todos foram aprovados (Quadro 7).</p>
{pre(pytest_txt, "Resultado dos testes automatizados", f"Fonte: elaborado pelos autores ({ANO}), arquivo docs/evidencias/evidencia_testes_pytest.txt.")}
{h2("s37")}
<p>O Quadro 8 apresenta os indicadores propostos para medir o impacto. Em um piloto real, a comparação seria feita antes e depois da implantação em uma subprefeitura, ao longo de três meses.</p>
{q_imp()}

{h1("s4")}
<p>O ZelaCidade demonstra que as técnicas estudadas até a Fase 3 (processamento de linguagem natural, visão computacional, IoT com MQTT, redes neurais, automação RPA, APIs REST, React e governança de dados) se combinam em uma solução simples para o cidadão e útil para o gestor. O cidadão apenas descreve o problema; o sistema entende, protege os dados, agrupa, prioriza por risco, responde e encaminha. Os sensores antecipam alagamentos sem depender de que alguém faça uma ligação.</p>
{h2("s41")}
<ul>
<li>As bases são sintéticas: o classificador teve {pct(nlp_m['acuracia_teste'])} no teste sintético e {pct(nlp_m['acuracia_holdout_manual'])} em relatos escritos à mão (n = 28), e o desempenho real precisa ser validado com dados abertos ou em um piloto.</li>
<li>A segmentação clássica subestima buracos grandes (IoU de 0,54) e não foi validada com fotos reais.</li>
<li>O firmware do ESP32 foi escrito para o Wokwi e não foi testado em hardware; o fluxo MQTT foi testado com simulador.</li>
<li>Nos testes automatizados, a integração com a Open-Meteo usou o modo offline (sem internet); na demonstração online, a chamada vai para a API real e a resposta indica a fonte usada.</li>
<li>A demonstração online usa armazenamento temporário: os dados enviados são descartados quando a instância é reciclada, e não há broker MQTT (o painel mostra leituras simuladas já processadas).</li>
<li>A cifra do contato é demonstrativa, e o login do gestor usa uma única conta de demonstração; em produção, seriam necessários gerenciador de chaves, contas individuais com perfis de acesso e autenticação em dois fatores.</li>
<li>O LIF é uma simulação em software, e o QUBO é resolvido por força bruta clássica, sem vantagem quântica nessa escala.</li>
</ul>
{h2("s42")}
<ul>
<li>Treinar com dados abertos do SP156 e com as reclassificações humanas;</li>
<li>Integrar um mapa real e o sistema oficial da prefeitura por API;</li>
<li>Oferecer canal por WhatsApp e acessibilidade por voz;</li>
<li>Realizar um piloto com três sensores reais em pontos históricos de alagamento.</li>
</ul>

<h1 id="ref" class="centro">REFERÊNCIAS</h1>
<div class="refs">
<p>BRADSKI, G. The OpenCV Library. <b>Dr. Dobb's Journal of Software Tools</b>, [s. l.], v. 25, n. 11, p. 120-125, 2000.</p>
<p>BRASIL. Lei n.º 13.709, de 14 de agosto de 2018. Lei Geral de Proteção de Dados Pessoais (LGPD). <b>Diário Oficial da União</b>: seção 1, Brasília, DF, p. 59, 15 ago. 2018. Disponível em: https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm. Acesso em: {ACESSO}.</p>
<p>CNN BRASIL. <b>Chuva gera alagamentos em São Paulo e ao menos 14 pontos intransitáveis, diz CGE</b>. São Paulo: CNN Brasil, [s. d.]. Disponível em: https://www.cnnbrasil.com.br/nacional/chuva-gera-alagamentos-em-sao-paulo-e-ao-menos-14-pontos-intransitaveis-diz-cge/. Acesso em: 5 nov. 2026.</p>
<p>FIAP. <b>FIAP-PORTFOLIO-AI</b>: template de repositório. [S. l.]: GitHub, [s. d.]. Disponível em: https://github.com/fiap-tutoria/FIAP-PORTFOLIO-AI. Acesso em: 5 nov. 2026.</p>
<p>NAÇÕES UNIDAS BRASIL. <b>Objetivos de Desenvolvimento Sustentável</b>. Brasília, DF: ONU Brasil, [s. d.]. Disponível em: https://brasil.un.org/pt-br/sdgs. Acesso em: {ACESSO}.</p>
<p>OPEN-METEO. <b>Weather Forecast API</b>. [S. l.]: Open-Meteo, [s. d.]. Disponível em: https://open-meteo.com/en/docs. Acesso em: 5 nov. 2026.</p>
<p>PEDREGOSA, F. et al. Scikit-learn: machine learning in Python. <b>Journal of Machine Learning Research</b>, [s. l.], v. 12, p. 2825-2830, 2011.</p>
<p>PREFEITURA DE SÃO PAULO. <b>Central SP156 atende cerca de 30 mil solicitações por dia</b>. São Paulo, 30 mar. 2022. Disponível em: https://prefeitura.sp.gov.br/w/noticia/central-sp-156-atende-cerca-de-30-mil-solicitacoes-por-dia. Acesso em: 5 nov. 2026.</p>
<p>PREFEITURA DE SÃO PAULO. <b>Prefeitura de São Paulo intensifica ações de zeladoria para melhorar tempo de atendimento aos munícipes</b>. São Paulo, 25 maio 2021. Disponível em: https://prefeitura.sp.gov.br/w/noticia/prefeitura-de-sao-paulo-intensifica-acoes-de-zeladoria-para-melhorar-tempo-de-atendimento-aos-municipes. Acesso em: 5 nov. 2026.</p>
</div>

<h1 id="apA" class="centro">APÊNDICE A – LINKS DA ENTREGA</h1>
{links_tabela(apendice=True)}
</body></html>"""


def render(html_str: str) -> bytes:
    tmp = ROOT / "docs" / "_entrega_abnt.html"
    tmp.write_text(html_str, encoding="utf-8")
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        pg.goto(tmp.as_uri())
        pg.wait_for_timeout(400)
        pdf = pg.pdf(format="A4", print_background=True, prefer_css_page_size=True)
        b.close()
    tmp.unlink()
    return pdf


def paginas_das_secoes(pdf: bytes) -> dict:
    r = PdfReader(io.BytesIO(pdf))
    textos = [(pg.extract_text() or "") for pg in r.pages]
    inicio = next(i for i, t in enumerate(textos) if t.strip().startswith("SUMÁRIO")) + 1
    res = {}
    for _, titulo, sid in SUMARIO:
        for i in range(inicio, len(textos)):
            linhas = [re.sub(r"\s+", " ", l).strip() for l in textos[i].splitlines()]
            if titulo in linhas:
                res[sid] = i  # índice físico 0-based = número ABNT (capa não é contada)
                inicio = i
                break
    return res


def numerar(pdf: bytes, a_partir: int) -> bytes:
    r = PdfReader(io.BytesIO(pdf))
    w = PdfWriter()
    for i, page in enumerate(r.pages):
        if i >= a_partir:
            larg, alt = float(page.mediabox.width), float(page.mediabox.height)
            buf = io.BytesIO()
            c = canvas.Canvas(buf, pagesize=(larg, alt))
            c.setFont("Helvetica", 10)
            c.drawRightString(larg - 2 * cm, alt - 2 * cm, str(i))
            c.save()
            buf.seek(0)
            page.merge_page(PdfReader(buf).pages[0])
        w.add_page(page)
    w.add_metadata({"/Title": "ZelaCidade: triagem inteligente de problemas urbanos",
                    "/Author": "; ".join(n for n, _ in INTEGRANTES), "/Subject": "FIAP Global Solution 2026.2 – CitizenTech"})
    out = io.BytesIO()
    w.write(out)
    return out.getvalue()


if __name__ == "__main__":
    pdf1 = render(montar_html({}))
    pags = paginas_das_secoes(pdf1)
    pdf2 = render(montar_html(pags))
    pags2 = paginas_das_secoes(pdf2)
    if pags2 != pags:  # estabiliza se o sumário mudou a paginação
        pdf2 = render(montar_html(pags2))
        pags = pags2
    final = numerar(pdf2, pags["s1"])
    destino = ROOT / "docs" / "GS_2026-2_ZelaCidade.pdf"
    destino.write_bytes(final)
    print("PDF ABNT gerado:", destino, "| páginas:", len(PdfReader(io.BytesIO(final)).pages), "| seções:", pags)
