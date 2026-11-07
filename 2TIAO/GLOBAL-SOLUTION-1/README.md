# FIAP - Faculdade de Informática e Administração Paulista

<p align="center">
<a href="https://www.fiap.com.br/">
  <img src="../../assets/logo-fiap.png"
       alt="FIAP - Faculdade de Informática e Administração Paulista"
       width="40%">
</a>
</p>

<br>

# ZelaCidade — triagem inteligente de problemas urbanos

**Global Solution 2026.2 · CitizenTech — Tecnologia centrada no cidadão · Turma 2TIAOR-2026**

## Nome do grupo

Sinapse Urbana

## 👨‍🎓 Integrantes:
- Miriã Leal Mantovani — RM567811
- João Pedro Santos Azevedo — RM566701

## 👩‍🏫 Professores:

### Tutor(a)
- Leonardo Ruiz Orabona

### Coordenador(a)
- <a href="https://www.linkedin.com/in/andregodoichiovato/">André Godoi Chiovato</a>

## 📜 Descrição

### O problema
Buracos, postes apagados, bueiros entupidos, árvores com risco de queda e calçadas sem acessibilidade
afetam o dia a dia de todo mundo. Na cidade de São Paulo, a central SP156 recebe **cerca de 30 mil ligações
e 15 mil mensagens por dia**, e tapa-buraco e poda estão entre os pedidos mais comuns
([Prefeitura de SP, 2022](https://prefeitura.sp.gov.br/w/noticia/central-sp-156-atende-cerca-de-30-mil-solicitacoes-por-dia)).
Em 2017 a cidade chegou a acumular **cerca de 250 mil solicitações de zeladoria pendentes**
([Prefeitura de SP, 2021](https://prefeitura.sp.gov.br/w/noticia/prefeitura-de-sao-paulo-intensifica-acoes-de-zeladoria-para-melhorar-tempo-de-atendimento-aos-municipes)).
Em dias de chuva forte, a cidade registra dezenas a centenas de pontos de alagamento.

Hoje o cidadão precisa saber **qual serviço escolher**, os relatos **chegam duplicados**, a ordem de
atendimento **não leva em conta o risco**, e o munícipe **não sabe o que acontece depois**.

### Quem se beneficia
- **Cidadãos**, especialmente pedestres, pessoas com deficiência, idosos e moradores de áreas que alagam.
- **Gestores e equipes de zeladoria**, que recebem uma fila priorizada, sem duplicados e com evidências.
- **A sociedade**, com indicadores públicos de prazo e transparência sobre o uso de dados.

### A solução
O cidadão descreve o problema **do jeito dele** (texto livre + foto opcional). O ZelaCidade:
1. **Oculta dados pessoais** (CPF, telefone, e-mail, placa) e valida a entrada — *Governança/LGPD*;
2. **Entende o texto**: categoria, órgão responsável e sinais de urgência — *NLP*;
3. **Analisa a foto**: qualidade, área danificada do asfalto e desfoque de rostos — *Visão computacional*;
4. **Agrupa relatos repetidos** num raio de 200 m (similaridade TF-IDF + distância geográfica);
5. **Calcula uma prioridade explicável** (0–100), o prazo (SLA) e consulta a **previsão de chuva** (API REST Open-Meteo);
6. **Responde ao cidadão** com protocolo, prazo e orientações em linguagem simples;
7. **Sensores IoT** em bueiros (ESP32 + MQTT) detectam a subida da água com **autoencoder** e **neurônio LIF**
   e abrem solicitações automaticamente antes do alagamento;
8. Um **robô RPA** encaminha ofícios por órgão, escala prazos vencidos e apaga contatos expirados;
9. **Painel React** para o gestor com indicadores, mapa, sensores ao vivo e revisão humana da IA.

<p align="center"><img src="docs/img/arquitetura.png" width="100%" alt="Arquitetura"></p>

### Disciplinas integradas (Fase 1 a 3 do 2º ano)

| Disciplina | Onde está no projeto | Arquivo |
|---|---|---|
| Busca de dados / APIs | Previsão de chuva via API REST Open-Meteo; API própria documentada (Swagger) | `src/backend/clima.py`, `app.py` |
| RPA e BPM | Robô que encaminha, gera ofícios/e-mails, escala SLA e faz expurgo LGPD; fluxo BPM | `src/backend/rpa_bot.py`, `docs/processo_bpmn.md` |
| Front-end (React + Vite) | App do cidadão e painel do gestor, responsivo | `src/frontend/` |
| NLP | Pré-processamento, TF-IDF palavras + caracteres, Regressão Logística, léxico de urgência, similaridade de cosseno | `src/backend/nlp.py` |
| IA Generativa / redes neurais | Autoencoder (família dos VAEs) que reconstrói o padrão normal do sensor; resposta em linguagem natural por template (LLM opcional) | `src/iot/anomalia.py`, `src/backend/resposta.py` |
| Visão computacional | CLAHE, filtro bilateral, correção de iluminação, Otsu, morfologia, contornos, Haar Cascade | `src/backend/visao.py` |
| IoT / MQTT / Node-RED | Firmware ESP32 (Wokwi), simulador, ponte MQTT, fluxo Node-RED | `src/iot/` |
| Governança de IA e dados | Login do gestor (hash PBKDF2, token assinado, limite de tentativas), mascaramento de PII, pseudonimização, consentimento, retenção, auditoria, revisão humana, transparência | `src/backend/governanca.py`, `db.py` |
| Computação neuromórfica | Neurônio Leaky Integrate-and-Fire simulado, orientado a eventos | `src/iot/anomalia.py` |
| Computação quântica | Formulação QUBO da alocação de equipes (resolvida classicamente; exploratória) | `src/backend/quantico_qubo.py` |

### ODS relacionados
- **ODS 11 – Cidades e comunidades sustentáveis** (11.2 acessibilidade, 11.5 redução de impactos de desastres como alagamentos, 11.7 espaços públicos seguros e acessíveis);
- **ODS 9 – Indústria, inovação e infraestrutura** (9.1 infraestrutura de qualidade e acessível);
- **ODS 16 – Paz, justiça e instituições eficazes** (16.6 instituições eficazes e transparentes, 16.7 participação).

**Como medir o impacto:** tempo médio de resolução, % concluídas no prazo, % de relatos agrupados
(retrabalho evitado), antecedência dos alertas de alagamento, nº de dados pessoais protegidos e
taxa de reclassificação humana (qualidade da IA). Todos esses indicadores já aparecem no painel e em `GET /api/indicadores`.

### Resultados obtidos (testados pela equipe)

| Componente | Métrica | Resultado | Base |
|---|---|---|---|
| NLP — categoria | Acurácia / F1-macro no teste (20%) | 99,3% / 0,993 | sintética |
| NLP — categoria | Acurácia em 28 relatos escritos à mão | 92,9% (2 erros) | manual, fora do gerador |
| Visão — segmentação | IoU médio em 12 imagens com gabarito | 0,908 (pior caso 0,539) | sintética |
| Visão — presença de buraco | Acerto | 12/12 | sintética |
| IoT — neurônio LIF | Disparos falsos em tempo seco (LIF × limiar simples) | 0 × 10–13 por sensor | simulada |
| IoT — antecedência | Spike LIF antes do nível crítico (30 cm) | 35 a 70 min | simulada |
| Sistema | Testes automatizados (pytest) | 27/27 aprovados | — |

Os números da base sintética são **otimistas**: o gerador usa um vocabulário limitado. O holdout manual é a melhor estimativa de uso real, e ainda assim é pequeno.
Reprodução: `python scripts/avaliar_modelos.py` → `docs/metricas.json` e figuras em `docs/img/`.

### Limitações
- Todos os dados são **de demonstração** (relatos, imagens e leituras de sensores gerados por `scripts/gerar_dados_demo.py`). Os números reais vêm só das fontes citadas.
- A segmentação de buracos é clássica (sem rede treinada) e depende do contraste. Ela subestima áreas grandes (IoU 0,54) e não foi validada com fotos reais.
- O firmware ESP32 foi escrito para o Wokwi e **não foi compilado em hardware**. A cadeia MQTT foi testada com o simulador Python + Mosquitto.
- O fluxo Node-RED é fornecido, mas foi testado apenas como importação; o painel principal é o React.
- Nos testes automatizados, a integração com a Open-Meteo usou o *fallback* offline (ambiente sem internet). Na demonstração online a chamada vai para a API real, e a resposta indica a fonte usada (`open-meteo` ou `fallback-offline`).
- A cifra do contato é demonstrativa (em produção: KMS/Vault). O login do gestor usa uma conta de demonstração; em produção: contas individuais, perfis de acesso e dois fatores. O modo LLM da resposta é opcional e não foi testado.
- O QUBO é exploratório e resolvido por força bruta clássica. Não há vantagem quântica nessa escala.

## 📁 Estrutura de pastas

* **`data/`** bases de demonstração: `solicitacoes_demo.csv` (1.400 relatos), `holdout_manual.csv` (28), `imagens_demo/` (12 imagens + gabaritos), `sensores_demo.csv` (6.048 leituras).
* **`docs/`** documentação, diagramas (`diagramas/`), capturas e figuras (`img/`), evidências de testes (`evidencias/`), `metricas.json`, roteiro do vídeo e PDF da entrega.
* **`index.py`, `public/`, `.vercelignore`** entrada da API na Vercel e front-end React compilado para a demonstração online.
* **`scripts/`** geração de dados, população do banco, avaliação dos modelos e capturas de tela.
* **`src/backend/`** API FastAPI e módulos de IA (NLP, visão, governança, priorização, RPA, QUBO).
* **`src/iot/`** firmware ESP32 (Wokwi), simulador e ponte MQTT, detector de anomalias e fluxo Node-RED.
* **`src/frontend/`** aplicação React (Vite).
* **`tests/`** testes automatizados (pytest).

## 📎 Links e Observações

### 🔗 Links do Projeto
* **[Vídeo demonstrativo (YouTube, não listado)](https://www.youtube.com/watch?v=tYKoKnDe_Nc)**: demonstração de 4:05 com "QUERO CONCORRER".
* **[Repositório GitHub (privado, compartilhado com fiap-tutoria)](https://github.com/joaostazevedo172/zelacidade)**: código, dados de demonstração e documentação.
* **[Demonstração online (Vercel)](https://zelacidade.vercel.app)**: app do cidadão, acompanhamento, painel do gestor e página de privacidade, com o banco de demonstração.
  * Painel do gestor (área restrita): usuário `gestor`, senha `zelacidade2026` (conta de demonstração).
  * A API está em [https://zelacidade.vercel.app/docs](https://zelacidade.vercel.app/docs) (Swagger).
  * Online não há broker MQTT, então o painel mostra leituras de sensores já processadas (simuladas).
  * Os dados enviados online são temporários e voltam ao estado de demonstração quando a instância é reciclada.

### 🔑 Acesso para a avaliação

| Área | Endereço | Login |
|---|---|---|
| App do cidadão (relatar e acompanhar) | https://zelacidade.vercel.app | não precisa |
| Painel do gestor (área restrita) | https://zelacidade.vercel.app/#painel | usuário `gestor` · senha `zelacidade2026` |
| API (Swagger) | https://zelacidade.vercel.app/docs | rotas do gestor: faça `POST /api/login` e use o token em *Authorize* |

As mesmas credenciais valem para rodar localmente. É uma conta de demonstração: em produção a senha é trocada pelas variáveis `ZELA_GESTOR_USUARIO`, `ZELA_GESTOR_SENHA_HASH` e `ZELA_SEGREDO`.

### 🧠 Decisões Técnicas
> **FastAPI + SQLite:** API leve, com documentação automática (/docs) e banco de arquivo único, fácil de rodar na correção.
> **TF-IDF + Regressão Logística** em vez de LLM para classificar: é explicável, roda offline, não envia dado do cidadão a terceiros e foi suficiente (92,9% no holdout manual). O TF-IDF de caracteres tolera erros de digitação.
> **Prioridade por escore aditivo explicável:** cada componente aparece para o cidadão e para o gestor. A IA sugere, e o gestor pode reclassificar (revisão humana, LGPD art. 20).
> **Autoencoder + LIF:** o autoencoder detecta "fora do normal" sem precisar de exemplos rotulados de enchente; o LIF filtra ruído e só gera evento numa subida sustentada (ideal para ESP32 a bateria).
> **MQTT:** protocolo leve publish/subscribe, padrão para sensores com conectividade instável.
> **Design system (front-end):** paleta fechada (canvas quente, tinta quase-preta, um acento azul), escala de espaço 8pt, Instrument Serif nos títulos e Manrope no texto (self-hosted via @fontsource), família de raios, três sombras e um único easing `cubic-bezier(0.16, 1, 0.3, 1)`, com `prefers-reduced-motion`. Todos os valores ficam em um único `:root` em `src/frontend/src/styles.css`.
> **Resposta por template:** determinística e auditável. LLM só como opção, recebendo o texto já mascarado.

### 📢 Observações Gerais
* **Participação na Competição:** [x] Sim, aceitamos participar / [ ] Não vamos participar. *(confirmar com o grupo)*

## 🔧 Como executar o código

**Pré-requisitos:** Python 3.11+ (testado em 3.13), Node.js 18+ (testado em 22), Mosquitto (broker MQTT), opcionalmente Node-RED.

```bash
# 1) Backend
cd 2TIAO/GLOBAL-SOLUTION-1
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt          # API + IoT + testes (requirements.txt = só a API)
python scripts/gerar_dados_demo.py        # gera as bases de demonstração
python scripts/popular_banco_demo.py      # cria data/zelacidade.db (180 solicitações + sensores demo)
uvicorn src.backend.app:app --port 8000   # API em http://localhost:8000/docs

# 2) Frontend (outro terminal)
cd src/frontend && npm install && npm run dev            # http://localhost:5173

# 3) IoT (outros terminais) — broker local
mosquitto -p 1883
python -m src.iot.ponte_mqtt --broker localhost --api http://localhost:8000
python -m src.iot.simulador_sensores --a-partir 2026-10-03T16:00 --velocidade 1200

# 4) Robô RPA (com a API rodando; faz login com a conta de demonstração do gestor)
python -m src.backend.rpa_bot --base-url http://localhost:8000
# Painel do gestor em http://localhost:5173/#painel → usuário gestor · senha zelacidade2026

# 5) Testes e métricas
pytest -v tests/
python scripts/avaliar_modelos.py
python -m src.backend.quantico_qubo
```

**ESP32 no Wokwi:** crie um projeto ESP32 em https://wokwi.com, cole `src/iot/esp32_wokwi/sketch.ino` e
`diagram.json` e adicione as bibliotecas de `libraries.txt`. O firmware publica no broker público
`broker.hivemq.com`; rode a ponte com `--broker broker.hivemq.com`.
**Node-RED:** instale `node-red-dashboard` e importe `src/iot/node_red/flows.json`.

---

## 🙏 Agradecimentos

Agradecemos ao nosso tutor, **Leonardo Ruiz Orabona**, e ao coordenador, **André Godoi Chiovato**, pela orientação e pelo apoio ao longo do curso e desta Global Solution.

---

## 📋 Licença

<img style="height:22px!important;margin-left:3px;vertical-align:text-bottom;" src="https://mirrors.creativecommons.org/presskit/icons/cc.svg?ref=chooser-v1"><img style="height:22px!important;margin-left:3px;vertical-align:text-bottom;" src="https://mirrors.creativecommons.org/presskit/icons/by.svg?ref=chooser-v1"><p xmlns:cc="http://creativecommons.org/ns#" xmlns:dct="http://purl.org/dc/terms/"><a property="dct:title" rel="cc:attributionURL" href="https://github.com/fiap-tutoria/FIAP-PORTFOLIO-AI">TEMPLATE - FIAP PORTFÓLIO AI</a> por <a rel="cc:attributionURL dct:creator" property="cc:attributionName" href="https://fiap.com.br">FIAP</a> está licenciado sobre <a href="http://creativecommons.org/licenses/by/4.0/?ref=chooser-v1" target="_blank" rel="license noopener noreferrer" style="display:inline-block;">Attribution 4.0 International</a>.</p>
