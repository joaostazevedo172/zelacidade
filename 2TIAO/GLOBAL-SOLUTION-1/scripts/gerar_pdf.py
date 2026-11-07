"""
Gera docs/GS_2026-2_ZelaCidade.pdf (HTML -> PDF via Playwright/Chromium).
Os trechos de código são extraídos dos arquivos-fonte (texto selecionável, não imagem).
Edite INTEGRANTES / GRUPO / LINKS abaixo e rode:  python scripts/gerar_pdf.py
"""
import html
import inspect
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from playwright.sync_api import sync_playwright  # noqa: E402

from src.backend import app as app_mod, governanca, nlp, priorizacao, quantico_qubo, rpa_bot, visao  # noqa: E402
from src.iot import anomalia  # noqa: E402

# ------------------------------------------------------------------ PREENCHER
GRUPO = "Sinapse Urbana"
TURMA = "2TIAOR-2026 — Graduação em Inteligência Artificial (2º ano)"
INTEGRANTES = [
    ("Miriã Leal Mantovani", "RM567811"),
    ("João Pedro Santos Azevedo", "RM566701"),
]
TUTOR = "Leonardo Ruiz Orabona"
COORDENADOR = "André Godoi Chiovato"
LINK_VIDEO = "https://www.youtube.com/watch?v=tYKoKnDe_Nc"
LINK_GITHUB = "https://github.com/joaostazevedo172/zelacidade"
LINK_VERCEL = "https://zelacidade.vercel.app"
# ---------------------------------------------------------------------------

M = json.loads((ROOT / "docs" / "metricas.json").read_text(encoding="utf-8"))
IMG = (ROOT / "docs" / "img").as_uri()


def code(obj_or_text, titulo, max_linhas=60):
    src = obj_or_text if isinstance(obj_or_text, str) else inspect.getsource(obj_or_text)
    linhas = src.rstrip().splitlines()
    if len(linhas) > max_linhas:
        linhas = linhas[:max_linhas] + ["    # ... (trecho abreviado — ver arquivo completo no repositório)"]
    return f'<figure class="code"><figcaption>{html.escape(titulo)}</figcaption><pre>{html.escape(chr(10).join(linhas))}</pre></figure>'


def fig(arquivo, legenda, largura="100%"):
    return f'<figure class="img"><img src="{IMG}/{arquivo}" style="max-width:{largura}"><figcaption>{legenda}</figcaption></figure>'


def pct(x):
    return f"{x * 100:.1f}%".replace(".", ",")


fonte_firmware = (ROOT / "src/iot/esp32_wokwi/sketch.ino").read_text(encoding="utf-8")
loop_fw = fonte_firmware[fonte_firmware.index("void loop()"):]

nlp_m, vis_m, iot_m = M["nlp"], M["visao"], M["iot_avaliacao"]
linhas_vis = "".join(
    f"<tr><td>{l['arquivo']}</td><td>{l['buracos_reais']}</td><td>{l['regioes_detectadas']}</td>"
    f"<td>{l['area_real_pct']}</td><td>{l['area_detectada_pct']}</td><td>{l['iou']}</td></tr>" for l in vis_m["imagens"])
linhas_iot = "".join(
    f"<tr><td>{k}</td><td>{v['nivel_max_cm']}</td><td>{v['falsos_disparos_tempo_seco_ingenuo']}</td>"
    f"<td>{v['falsos_disparos_tempo_seco_LIF']}</td><td>{v['spikes_durante_chuva_LIF']}</td>"
    f"<td>{v['antecedencia_spike_ate_nivel_critico_min']} min</td><td>{v['alertas_com_nivel_normal_(<15cm)']}</td></tr>"
    for k, v in iot_m.items())
linhas_f1 = "".join(f"<tr><td>{nlp.CATEGORIAS_LEGIVEIS[k]}</td><td>{v:.3f}</td></tr>" for k, v in nlp_m["f1_por_classe_teste"].items())
erros_hd = "".join(f"<li>“{html.escape(e['texto'])}” — esperado <i>{e['esperado']}</i>, previsto <i>{e['previsto']}</i></li>" for e in nlp_m["erros_holdout"])
pytest_txt = html.escape((ROOT / "docs/evidencias/evidencia_testes_pytest.txt").read_text(encoding="utf-8"))
ponte_txt = html.escape("\n".join((ROOT / "docs/evidencias/evidencia_ponte_mqtt.log").read_text(encoding="utf-8").splitlines()[18:40]))
oficio_txt = html.escape("\n".join((ROOT / "docs/evidencias/oficio_drenagem_exemplo.txt").read_text(encoding="utf-8").splitlines()[:14]))
integrantes_html = "".join(f"<li><b>{n}</b> — {rm}</li>" for n, rm in INTEGRANTES)

HTML = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><style>
@page {{ size: A4; margin: 20mm 18mm 18mm 18mm; }}
body {{ font-family: 'Inter','Segoe UI',Arial,sans-serif; font-size: 10.5pt; line-height: 1.5; color: #1b2430; }}
h1 {{ font-size: 18pt; color: #083f76; border-bottom: 2px solid #083f76; padding-bottom: 4px; margin-top: 0; page-break-before: always; }}
h2 {{ font-size: 13pt; color: #0b5cab; margin: 18px 0 6px; page-break-after: avoid; }}
h3 {{ font-size: 11pt; margin: 12px 0 4px; page-break-after: avoid; }}
p {{ margin: 5px 0; text-align: justify; }}
a {{ color: #0b5cab; }}
table {{ border-collapse: collapse; width: 100%; font-size: 9pt; margin: 8px 0; page-break-inside: avoid; }}
th, td {{ border: 1px solid #cfd8e3; padding: 4px 6px; text-align: left; vertical-align: top; }}
th {{ background: #eaf2fc; }}
figure {{ margin: 10px 0; page-break-inside: avoid; }}
figure.img {{ text-align: center; }}
figure.img img {{ border: 1px solid #dde3ea; max-height: 200mm; width: auto; }}
figure.img.alto img {{ max-height: 150mm; }}
figcaption {{ font-size: 8.5pt; color: #5b6776; margin-top: 3px; }}
figure.code figcaption {{ font-weight: 600; color: #083f76; margin: 0 0 2px; }}
pre {{ font-family: 'DejaVu Sans Mono',Consolas,monospace; font-size: 7.6pt; line-height: 1.35; background: #f6f8fa; border: 1px solid #dde3ea;
      border-radius: 4px; padding: 7px 9px; white-space: pre-wrap; word-break: break-word; margin: 0; }}
.capa {{ height: 250mm; display: flex; flex-direction: column; justify-content: space-between; }}
.capa h1 {{ page-break-before: avoid; border: 0; font-size: 28pt; margin: 0; }}
.capa .sub {{ font-size: 13pt; color: #0b5cab; }}
.capa ul {{ list-style: none; padding: 0; font-size: 11.5pt; }}
.caixa {{ background: #fff4e5; border-left: 4px solid #ef6c00; padding: 7px 10px; margin: 8px 0; font-size: 9.5pt; }}
.ok {{ background: #e8f5e9; border-left-color: #2e7d32; }}
.duas {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }}
.sumario li {{ margin: 3px 0; }}
</style></head><body>

<section class="capa">
  <div>
    <p style="font-size:11pt;color:#5b6776">FIAP — Faculdade de Informática e Administração Paulista</p>
    <p style="font-size:11pt;color:#5b6776">Global Solution 2026.2 · CitizenTech — Tecnologia centrada no cidadão</p>
    <br><br>
    <h1>ZelaCidade</h1>
    <p class="sub">Triagem inteligente de problemas urbanos com NLP, visão computacional, IoT e automação</p>
  </div>
  <div>
    <p><b>Turma:</b> {TURMA}</p>
    <p><b>Grupo:</b> {GRUPO}</p>
    <p><b>Integrantes:</b></p>
    <ul>{integrantes_html}</ul>
    <p><b>Tutor:</b> {TUTOR} · <b>Coordenador:</b> {COORDENADOR}</p>
  </div>
  <div>
    <p><b>Vídeo demonstrativo:</b> <a href="{LINK_VIDEO}">{LINK_VIDEO}</a></p>
    <p><b>Repositório GitHub (privado, compartilhado com fiap-tutoria):</b> <a href="{LINK_GITHUB}">{LINK_GITHUB}</a></p>
    <p><b>Demonstração online:</b> <a href="{LINK_VERCEL}">{LINK_VERCEL}</a></p>
    <p style="color:#5b6776">São Paulo, novembro de 2026</p>
  </div>
</section>

<h1>Sumário</h1>
<ol class="sumario">
<li>Introdução — problema, contexto, público, objetivo e ODS</li>
<li>Desenvolvimento — arquitetura, dados, tecnologias por disciplina, códigos principais, governança</li>
<li>Resultados obtidos — métricas, testes, telas e evidências</li>
<li>Conclusões — limitações, impacto e próximos passos</li>
<li>Referências e links</li>
</ol>
<div class="caixa"><b>Transparência sobre os dados:</b> todas as bases usadas nos testes (relatos de cidadãos, fotos de asfalto e
leituras de sensores) são <b>sintéticas, de demonstração</b>, geradas pelo script <code>scripts/gerar_dados_demo.py</code>. Os números
reais deste documento vêm das fontes citadas. Os resultados de modelos foram medidos pela equipe e podem ser reproduzidos com
<code>python scripts/avaliar_modelos.py</code>.</div>

<h1>1. Introdução</h1>
<h2>1.1 O problema</h2>
<p>A zeladoria urbana (tapa-buraco, iluminação pública, limpeza, poda de árvores, drenagem, calçadas e sinalização) é o serviço
público que o cidadão mais sente no dia a dia. Em São Paulo, a central SP156 recebe <b>cerca de 30 mil ligações e 15 mil mensagens
por dia</b>, com tapa-buraco e poda entre os pedidos mais frequentes (Prefeitura de São Paulo, 2022). Em 2017 a cidade chegou a ter
<b>cerca de 250 mil solicitações de zeladoria pendentes</b> (Prefeitura de São Paulo, 2021). Em dias de chuva forte, o CGE
registra dezenas a centenas de pontos de alagamento, muitos ligados a bueiros entupidos.</p>
<p>Ao conversar sobre o fluxo atual, identificamos quatro dores:</p>
<ul>
<li><b>Barreira de entrada:</b> o cidadão precisa escolher o serviço certo numa lista longa, com termos técnicos;</li>
<li><b>Duplicidade:</b> vários vizinhos relatam o mesmo buraco, e cada relato vira um chamado separado;</li>
<li><b>Fila sem risco:</b> a ordem é cronológica, e um bueiro entupido antes de uma tempestade espera como uma lixeira quebrada;</li>
<li><b>Falta de retorno:</b> o munícipe não sabe para onde foi o pedido nem quando será atendido.</li>
</ul>
<h2>1.2 Público beneficiado</h2>
<p><b>Cidadãos</b>, principalmente pedestres, pessoas com deficiência, idosos, pais com carrinhos e moradores de áreas sujeitas a
alagamento. <b>Gestores e equipes</b> de subprefeituras e secretarias, que passam a receber uma fila priorizada, sem duplicados e com
evidências. <b>A sociedade</b>, que ganha indicadores públicos de prazo e transparência sobre o uso de dados pessoais.</p>
<h2>1.3 Objetivo</h2>
<p>Construir uma prova de conceito em que o cidadão relata um problema <b>em linguagem natural</b> (com foto opcional) e o sistema,
de forma explicável e respeitando a LGPD: classifica o problema, encontra o órgão responsável, agrupa relatos repetidos, calcula uma
prioridade baseada em risco, responde ao cidadão com protocolo e prazo e encaminha automaticamente. Sensores IoT em bueiros
antecipam alagamentos e abrem chamados sozinhos.</p>
<h2>1.4 Objetivos de Desenvolvimento Sustentável</h2>
<table><tr><th>ODS</th><th>Meta</th><th>Contribuição do ZelaCidade</th></tr>
<tr><td><b>11</b> Cidades e comunidades sustentáveis</td><td>11.2, 11.5, 11.7</td><td>Prioriza calçadas e acessibilidade; alerta de alagamento 35–70 min antes do nível crítico (simulação); espaços públicos mais seguros (iluminação, sinalização).</td></tr>
<tr><td><b>9</b> Indústria, inovação e infraestrutura</td><td>9.1</td><td>Manutenção de infraestrutura orientada por dados e evidências (foto, sensor, relatos agrupados).</td></tr>
<tr><td><b>16</b> Paz, justiça e instituições eficazes</td><td>16.6, 16.7</td><td>Protocolo e acompanhamento público, trilha de auditoria, prazos (SLA) e decisões da IA explicadas e revisáveis.</td></tr></table>

<h1>2. Desenvolvimento</h1>
<h2>2.1 Funcionamento e arquitetura</h2>
{fig("arquitetura.png", "Figura 1 — Arquitetura do ZelaCidade.")}
<p><b>Fluxo do cidadão:</b> app React → <code>POST /api/solicitacoes</code> → mascaramento de dados pessoais → NLP (categoria,
urgência) → visão computacional na foto → busca de duplicados até 200 m → previsão de chuva (Open-Meteo) → escore de prioridade
explicável, SLA e órgão → protocolo e resposta. <b>Fluxo IoT:</b> ESP32 com ultrassônico na tampa do bueiro → MQTT → ponte Python
com autoencoder e neurônio LIF → em caso de alerta, a API abre uma solicitação automática. <b>Back-office:</b> robô RPA a cada
15 minutos gera ofícios e e-mails por órgão, escala prazos vencidos e apaga contatos após o prazo de retenção. O gestor usa o
painel para acompanhar indicadores, mudar status e corrigir a categoria sugerida pela IA.</p>

<h2>2.2 Tecnologias por disciplina e justificativa</h2>
<table><tr><th>Disciplina</th><th>Aplicação</th><th>Por que essa escolha</th></tr>
<tr><td>Busca de dados / APIs REST</td><td>API própria FastAPI (Swagger em /docs) e consumo da API Open-Meteo</td><td>Padrão REST integra app, robô, sensores e painel. A chuva prevista muda o risco de um bueiro entupido.</td></tr>
<tr><td>RPA e BPM</td><td>Robô em Python que opera a API como um atendente; processo modelado (Fig. 2)</td><td>Elimina a etapa manual de triagem e encaminhamento, a mais lenta do fluxo atual.</td></tr>
<tr><td>Front-end React</td><td>App do cidadão (prévia da IA em tempo real, protocolo, acompanhamento) e painel do gestor (Recharts)</td><td>Componentes reutilizáveis, responsivo (testado em 390 px), uma só base para cidadão e gestor.</td></tr>
<tr><td>NLP</td><td>Pré-processamento, TF-IDF de palavras e de caracteres, Regressão Logística, léxico de urgência, similaridade de cosseno</td><td>Explicável, rápido, roda offline e não envia dados do cidadão a terceiros. N-gramas de caracteres toleram erros de digitação.</td></tr>
<tr><td>IA Generativa / redes neurais</td><td>Autoencoder (rede que <i>regera</i> a entrada, mesma família dos VAEs) para anomalias no sensor; geração de resposta em linguagem natural (template, LLM opcional)</td><td>Detecta o "fora do normal" sem precisar de exemplos rotulados de enchente. A resposta por template é auditável.</td></tr>
<tr><td>Visão computacional</td><td>Qualidade (Laplaciano), CLAHE, filtro bilateral, correção de iluminação, Otsu, morfologia, contornos; Haar Cascade para rostos</td><td>Estima a gravidade do buraco pela foto e protege a privacidade de quem aparece nela.</td></tr>
<tr><td>IoT / MQTT / Node-RED</td><td>Firmware ESP32 (HC-SR04, DHT22, potenciômetro como pluviômetro), simulador, ponte MQTT, fluxo Node-RED</td><td>MQTT é leve e tolera conexões instáveis, o cenário típico de sensores urbanos.</td></tr>
<tr><td>Governança de IA e dados</td><td>Mascaramento de PII, pseudonimização, consentimento, retenção, auditoria, revisão humana, página de transparência</td><td>Exigências da LGPD (arts. 6, 9, 18 e 20) e confiança do cidadão.</td></tr>
<tr><td>Computação neuromórfica</td><td>Neurônio Leaky Integrate-and-Fire em software</td><td>Processamento por eventos: o sensor só "fala" quando há subida sustentada, o que economiza bateria e rede.</td></tr>
<tr><td>Computação quântica</td><td>Formulação QUBO da alocação de equipes, resolvida classicamente</td><td>Mostra como o problema seria levado a um annealer/QAOA. É exploratória e não interfere nas decisões do sistema.</td></tr></table>
{fig("processo.png", "Figura 2 — Processo de atendimento TO-BE (BPM). Tabela de atividades em docs/processo_bpmn.md.", "100%").replace('class="img"', 'class="img alto"')}

<h2>2.3 Origem e tratamento dos dados</h2>
<table><tr><th>Base</th><th>Origem</th><th>Tamanho</th><th>Tratamento</th><th>Limitações e cuidados</th></tr>
<tr><td>solicitacoes_demo.csv</td><td><b>Sintética</b>: gerador combinatório com 7 categorias inspiradas nos serviços do SP156, ruído de escrita informal (minúsculas, sem acento, abreviações, letras faltando), 10% de relatos com dois problemas e 15% com dados pessoais fictícios</td><td>1.400 relatos (200/categoria)</td><td>Normalização, remoção de stopwords e gírias, TF-IDF; divisão estratificada 80/20</td><td>Vocabulário limitado, o que deixa o teste otimista. Por isso criamos o holdout manual.</td></tr>
<tr><td>holdout_manual.csv</td><td>Escrito à mão pela equipe, sem usar o gerador</td><td>28 relatos</td><td>Só avaliação</td><td>Amostra pequena (intervalo de confiança largo)</td></tr>
<tr><td>imagens_demo/</td><td><b>Sintética</b>: textura de asfalto com ruído, pedriscos, gradiente de sol/sombra, faixa pintada (distrator) e 0–3 buracos com borda irregular, com <b>máscara-gabarito</b></td><td>12 imagens</td><td>Redimensionamento, reencode JPEG (remove EXIF), segmentação</td><td>Não substitui fotos reais (reflexo, poça, sombra de carro)</td></tr>
<tr><td>sensores_demo.csv</td><td><b>Simulada</b>: modelo físico simples (chuva aumenta o nível, drenagem reduz), ruído gaussiano, 2 eventos de chuva forte; BUE-001 com drenagem pior</td><td>6.048 leituras (3 sensores × 7 dias × 5 min)</td><td>Janelas de 1 h normalizadas; treino só em tempo seco e nível de base</td><td>Não representa entupimento progressivo nem falha de sensor</td></tr>
<tr><td>Open-Meteo</td><td>API pública real de previsão do tempo</td><td>sob demanda</td><td>Soma da chuva prevista em 24 h, cache de 30 min</td><td>Sem internet, usa <i>fallback</i> identificado na resposta</td></tr></table>

<h2>2.4 Códigos principais</h2>
<h3>NLP — pré-processamento, representação e classificação</h3>
{code(nlp.preprocessar, "src/backend/nlp.py — preprocessar()")}
{code(nlp.construir_pipeline, "src/backend/nlp.py — TF-IDF (palavras + caracteres) + Regressão Logística")}
{code(nlp.calcular_urgencia, "src/backend/nlp.py — urgência por léxico de risco (combinação 1 - Π(1 - p))")}
<p>A <b>duplicidade</b> combina geografia e texto: relatos abertos da mesma categoria até 200 m são comparados por similaridade de cosseno entre vetores TF-IDF.</p>
{code(app_mod.buscar_duplicados, "src/backend/app.py — buscar_duplicados()")}
<h3>Visão computacional</h3>
{code(visao.segmentar_buracos, "src/backend/visao.py — segmentação de áreas danificadas")}
{code(visao.anonimizar_rostos, "src/backend/visao.py — desfoque de rostos (LGPD)")}
<h3>Governança e priorização</h3>
{code(governanca.mascarar_pii, "src/backend/governanca.py — mascaramento de dados pessoais")}
{code(priorizacao.calcular_prioridade, "src/backend/priorizacao.py — escore explicável, SLA e órgão")}
<h3>IoT, autoencoder e neurônio LIF</h3>
{code(loop_fw, "src/iot/esp32_wokwi/sketch.ino — loop() do ESP32 (C++/Arduino)", 45)}
{code(anomalia.NeuronioLIF, "src/iot/anomalia.py — neurônio Leaky Integrate-and-Fire")}
{code(anomalia.DetectorSensor.processar, "src/iot/anomalia.py — autoencoder + LIF + regra de alerta")}
<h3>Automação (RPA)</h3>
{code(rpa_bot.executar, "src/backend/rpa_bot.py — rotina do robô", 48)}
<h3>Fundamentos quânticos (exploratório)</h3>
{code(quantico_qubo.montar_qubo, "src/backend/quantico_qubo.py — matriz QUBO")}

<h2>2.5 Governança e proteção de dados (LGPD)</h2>
<table><tr><th>Princípio</th><th>Implementação</th></tr>
<tr><td>Minimização e finalidade</td><td>O texto público é guardado com CPF, telefone, e-mail e placa substituídos por marcadores. A coordenada é a do problema.</td></tr>
<tr><td>Consentimento</td><td>Contato só com caixa de consentimento marcada; guardado pseudonimizado (HMAC-SHA256) e cifrado (cifra demonstrativa).</td></tr>
<tr><td>Retenção</td><td>O contato expira 90 dias após o prazo; o robô RPA apaga e registra o expurgo na auditoria.</td></tr>
<tr><td>Segurança da imagem</td><td>Reencode JPEG remove EXIF/GPS; rostos desfocados antes de salvar.</td></tr>
<tr><td>Revisão de decisão automatizada (art. 20)</td><td>O gestor pode reclassificar; a ação fica auditada como <code>RECLASSIFICADA_HUMANO</code> e pode servir para retreino.</td></tr>
<tr><td>Transparência</td><td>Página "Privacidade" e endpoint <code>/api/transparencia</code>; a API nunca devolve dados de contato.</td></tr>
<tr><td>Qualidade dos dados</td><td>Validação de tamanho do texto, coordenadas no território nacional, tipo e tamanho do arquivo; controle de nitidez da foto.</td></tr></table>

<h1>3. Resultados obtidos</h1>
<div class="caixa ok">Todos os resultados abaixo foram <b>executados e medidos pela equipe</b> sobre as bases de demonstração identificadas na seção 2.3.</div>
<h2>3.1 NLP</h2>
<div class="duas"><div>
<table><tr><th>Métrica</th><th>Valor</th></tr>
<tr><td>Acurácia — teste sintético (n={nlp_m['n_teste']})</td><td>{pct(nlp_m['acuracia_teste'])}</td></tr>
<tr><td>F1-macro — teste sintético</td><td>{nlp_m['f1_macro_teste']:.3f}</td></tr>
<tr><td><b>Acurácia — holdout manual (n=28)</b></td><td><b>{pct(nlp_m['acuracia_holdout_manual'])}</b></td></tr>
<tr><td>F1-macro — holdout manual</td><td>{nlp_m['f1_macro_holdout_manual']:.3f}</td></tr></table>
</div><div><table><tr><th>Categoria</th><th>F1 (teste)</th></tr>{linhas_f1}</table></div></div>
<p><b>Erros no holdout manual</b>, que mostram o limite do vocabulário sintético:</p><ul>{erros_hd}</ul>
{fig("nlp_matriz_confusao.png", "Figura 3 — Matrizes de confusão: teste sintético × holdout escrito à mão.")}

<h2>3.2 Visão computacional</h2>
<p>IoU médio de <b>{vis_m['iou_medio']:.3f}</b> e acerto de presença de buraco em <b>{int(vis_m['acerto_presenca_buraco'] * 12)}/12</b> imagens. O pior caso
(asfalto_04, buracos grandes e sobrepostos) teve IoU 0,539: a limiarização de Otsu subestima áreas muito grandes.</p>
<table><tr><th>Imagem</th><th>Buracos reais</th><th>Regiões detectadas</th><th>Área real %</th><th>Área detectada %</th><th>IoU</th></tr>{linhas_vis}</table>
{fig("visao_segmentacao.png", "Figura 4 — Original sintético, contorno detectado e gabarito (o último é o pior caso).", "88%")}

<h2>3.3 IoT, autoencoder e neurônio LIF</h2>
<p>Autoencoder 12→6→3→6→12 treinado com {M['iot_autoencoder']['n_janelas_treino']} janelas de tempo seco; limiar = percentil 99,5 do erro de reconstrução.
O neurônio LIF foi comparado a um limiar ingênuo (subida &gt; 0,6 cm em 5 min):</p>
<table><tr><th>Sensor</th><th>Nível máx. (cm)</th><th>Disparos falsos tempo seco — limiar simples</th><th>Disparos falsos tempo seco — LIF</th><th>Spikes LIF na chuva</th><th>Antecedência até 30 cm</th><th>Alertas com nível normal</th></tr>{linhas_iot}</table>
{fig("iot_lif_autoencoder.png", "Figura 5 — Evento de chuva simulado: nível e alertas, potencial de membrana LIF e spikes, erro do autoencoder (escala log).", "92%")}
<p><b>Teste ponta a ponta com MQTT real</b> (Mosquitto local + simulador + ponte + API). Trecho do log, em que a ponte abre solicitações automaticamente:</p>
<pre>{ponte_txt}</pre>

<h2>3.4 Automação RPA</h2>
<p>Execução do robô sobre o banco de demonstração: {json.loads((ROOT / 'docs/evidencias/rpa_resumo_exemplo.json').read_text())['encaminhadas']} solicitações encaminhadas, 7 ofícios (um por órgão)
e escalonamento das solicitações com prazo vencido. Início do ofício gerado para Drenagem (a solicitação do sensor aparece em 1º lugar, P1):</p>
<pre>{oficio_txt}</pre>

<h2>3.5 Telas do protótipo</h2>
<div class="duas">{fig("01_relatar_previa_ia.png", "Figura 6 — Relato com prévia da IA em tempo real e aviso de dados pessoais.")}
{fig("02_resultado_protocolo.png", "Figura 7 — Protocolo, prioridade explicada, CPF removido e análise da foto.")}</div>
<div class="duas">{fig("03_acompanhar.png", "Figura 8 — Acompanhamento com linha do tempo e auditoria.")}
{fig("06_transparencia_lgpd.png", "Figura 9 — Página de privacidade e trilha de auditoria.")}</div>
{fig("04_painel_gestor.png", "Figura 10 — Painel do gestor: indicadores, gráficos, mapa, sensores ao vivo e fila (solicitações IoT no topo).", "78%")}
{fig("07_mobile.png", "Figura 11 — Versão mobile (390 px).", "28%")}

<h2>3.6 Testes automatizados</h2>
<p>23 testes (pytest) cobrem NLP, LGPD, validação, priorização, duplicados, visão, upload inválido, LIF, autoencoder, IoT → solicitação,
robô RPA (inclusive SLA vencido), revisão humana, indicadores e QUBO.</p>
<pre>{pytest_txt}</pre>

<h2>3.7 Como medir o impacto</h2>
<table><tr><th>Indicador</th><th>Como é medido</th><th>ODS</th><th>Valor no banco demo*</th></tr>
<tr><td>Tempo médio de resolução</td><td>conclusão − abertura (painel)</td><td>11, 16</td><td>99,6 h</td></tr>
<tr><td>% concluídas no prazo</td><td>conclusão ≤ prazo do SLA</td><td>16.6</td><td>82,5%</td></tr>
<tr><td>Retrabalho evitado</td><td>% de relatos agrupados como duplicados</td><td>16.6</td><td>9,2%</td></tr>
<tr><td>Antecedência de alertas de alagamento</td><td>spike LIF − instante em que atinge 30 cm</td><td>11.5</td><td>35–70 min</td></tr>
<tr><td>Proteção de dados</td><td>nº de relatos com PII mascarada; contatos expurgados</td><td>16</td><td>20 relatos</td></tr>
<tr><td>Qualidade da IA</td><td>taxa de reclassificação humana</td><td>16.7</td><td>— (precisa de uso real)</td></tr>
<tr><td>Acessibilidade</td><td>tempo de resolução de "calçada/acessibilidade" vs. média</td><td>11.2</td><td>— (precisa de uso real)</td></tr></table>
<p style="font-size:9pt">*Status e datas de conclusão do banco demo foram <b>sorteados</b> (scripts/popular_banco_demo.py) só para demonstrar o cálculo; não são resultados de impacto.
Num piloto real, a comparação seria antes/depois numa subprefeitura, por 3 meses.</p>

<h1>4. Conclusões</h1>
<p>O ZelaCidade mostra que técnicas estudadas nas Fases 1 a 3 (NLP, visão computacional, IoT com MQTT, redes neurais, automação
RPA, APIs REST, React e governança de dados) se combinam numa solução simples para o cidadão e útil para o gestor. O cidadão só
descreve o problema; o sistema entende, protege os dados, agrupa, prioriza por risco, responde e encaminha. Os sensores antecipam
alagamentos sem depender de alguém ligar.</p>
<h2>4.1 Limitações</h2>
<ul>
<li>Bases sintéticas: o classificador teve 99,3% no teste sintético, mas 92,9% em relatos escritos à mão (n=28). O desempenho real precisa ser validado com dados abertos do SP156 ou num piloto.</li>
<li>A segmentação clássica subestima buracos grandes (IoU 0,54) e não foi validada com fotos reais. O próximo passo é uma CNN de segmentação (ex.: U-Net) treinada em bases públicas de buracos.</li>
<li>O firmware do ESP32 foi escrito para o Wokwi e não foi testado em hardware; o fluxo MQTT foi testado com simulador.</li>
<li>Nos testes automatizados, a integração Open-Meteo usou o <i>fallback</i> offline (sem internet). Na demonstração online a chamada vai para a API real, e a resposta indica a fonte usada.</li>
<li>A demonstração online (Vercel) usa o banco de demonstração em memória temporária: os dados enviados lá somem quando a instância é reciclada, e não há broker MQTT (o painel mostra leituras simuladas já processadas).</li>
<li>A cifra do contato é demonstrativa; em produção, usar gerenciador de chaves (KMS/Vault), HTTPS e autenticação do painel do gestor (não implementada).</li>
<li>O LIF é uma simulação em software, não hardware neuromórfico. O QUBO é resolvido por força bruta clássica; não há vantagem quântica nessa escala.</li>
</ul>
<h2>4.2 Próximos passos</h2>
<ul><li>Treinar com dados abertos do SP156 e com as reclassificações humanas (aprendizado contínuo);</li>
<li>Mapa real (Leaflet/OpenStreetMap) e integração com o sistema oficial da prefeitura por API;</li>
<li>Canal por WhatsApp e acessibilidade por voz (speech-to-text);</li>
<li>Piloto com 3 sensores reais em pontos históricos de alagamento.</li></ul>

<h1>5. Referências e links</h1>
<ul>
<li>PREFEITURA DE SÃO PAULO. <i>Central SP156 atende cerca de 30 mil solicitações por dia</i>. 30 mar. 2022. https://prefeitura.sp.gov.br/w/noticia/central-sp-156-atende-cerca-de-30-mil-solicitacoes-por-dia</li>
<li>PREFEITURA DE SÃO PAULO. <i>Prefeitura de São Paulo intensifica ações de zeladoria para melhorar tempo de atendimento aos munícipes</i>. 25 mai. 2021. https://prefeitura.sp.gov.br/w/noticia/prefeitura-de-sao-paulo-intensifica-acoes-de-zeladoria-para-melhorar-tempo-de-atendimento-aos-municipes</li>
<li>CNN BRASIL. <i>Chuva gera alagamentos em São Paulo e ao menos 14 pontos intransitáveis, diz CGE</i>. https://www.cnnbrasil.com.br/nacional/chuva-gera-alagamentos-em-sao-paulo-e-ao-menos-14-pontos-intransitaveis-diz-cge/</li>
<li>BRASIL. Lei nº 13.709/2018 — Lei Geral de Proteção de Dados Pessoais (LGPD).</li>
<li>ONU BRASIL. Objetivos de Desenvolvimento Sustentável 9, 11 e 16. https://brasil.un.org/pt-br/sdgs</li>
<li>Open-Meteo Weather Forecast API. https://open-meteo.com/en/docs</li>
<li>Bibliotecas: FastAPI, scikit-learn, OpenCV, paho-mqtt, React, Vite, Recharts, Wokwi, Node-RED.</li>
</ul>
<h2>Links da entrega</h2>
<table><tr><th>Item</th><th>Link</th></tr>
<tr><td>Vídeo demonstrativo (YouTube, não listado)</td><td><a href="{LINK_VIDEO}">{LINK_VIDEO}</a></td></tr>
<tr><td>Repositório GitHub privado (compartilhado com <b>fiap-tutoria</b>)</td><td><a href="{LINK_GITHUB}">{LINK_GITHUB}</a></td></tr>
<tr><td>Demonstração online (Vercel): app, painel e API</td><td><a href="{LINK_VERCEL}">{LINK_VERCEL}</a> · API: <a href="{LINK_VERCEL}/docs">{LINK_VERCEL}/docs</a></td></tr>
<tr><td>Pasta da entrega no repositório</td><td>2TIAO/GLOBAL-SOLUTION-1/ (instruções de execução no README.md)</td></tr></table>
</body></html>"""

out_html = ROOT / "docs" / "entrega.html"
out_html.write_text(HTML, encoding="utf-8")
pdf = ROOT / "docs" / "GS_2026-2_ZelaCidade.pdf"
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page()
    pg.goto(out_html.as_uri())
    pg.wait_for_timeout(500)
    pg.pdf(path=str(pdf), format="A4", print_background=True,
           display_header_footer=True, header_template="<div></div>",
           footer_template='<div style="font-size:8px;width:100%;text-align:center;color:#888">ZelaCidade — GS 2026.2 · <span class="pageNumber"></span>/<span class="totalPages"></span></div>',
           margin={"top": "18mm", "bottom": "16mm", "left": "16mm", "right": "16mm"})
    b.close()
out_html.unlink()
print("PDF gerado:", pdf)
