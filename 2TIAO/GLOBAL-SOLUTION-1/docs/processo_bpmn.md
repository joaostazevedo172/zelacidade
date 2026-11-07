# Processo de atendimento (BPM) — ZelaCidade

Diagrama-fonte: `docs/diagramas/processo.mmd` · imagem: `docs/img/processo.png`

<p align="center"><img src="img/processo.png" width="70%"></p>

| # | Atividade | Responsável | Tipo | Automação |
|---|---|---|---|---|
| 1 | Relatar problema (texto, foto, local) | Cidadão / sensor IoT | Evento de início | App React / ponte MQTT |
| 2 | Validar entrada e mascarar dados pessoais | Sistema | Tarefa de serviço | `governanca.py` |
| 3 | Classificar categoria e urgência | Sistema (IA) | Tarefa de serviço | `nlp.py` |
| 4 | Verificar duplicados até 200 m | Sistema (IA) | Gateway exclusivo | `app.buscar_duplicados` |
| 5 | Calcular prioridade, SLA e órgão | Sistema | Regra de negócio | `priorizacao.py` |
| 6 | Emitir protocolo e resposta | Sistema | Tarefa de envio | `resposta.py` |
| 7 | Encaminhar ofício e e-mail ao órgão | Robô RPA | Tarefa de robô (a cada 15 min) | `rpa_bot.py` |
| 8 | Executar o reparo e atualizar status | Equipe do órgão | Tarefa de usuário | Painel do gestor |
| 9 | Revisar a categoria sugerida pela IA (se necessário) | Gestor | Tarefa de usuário | Painel do gestor |
| 10 | Controlar SLA e escalar atrasos | Robô RPA | Gateway + evento de tempo | `rpa_bot.py` |
| 11 | Expurgar o contato após a retenção | Robô RPA | Tarefa de serviço | `rpa_bot.expurgar_contatos_expirados` |

**Situação atual (AS-IS):** o cidadão escolhe o serviço certo entre dezenas, os relatos duplicados viram chamados
separados, a fila é cronológica e o cidadão raramente recebe retorno.

**Situação proposta (TO-BE):** texto livre, triagem automática, agrupamento de duplicados, fila por risco,
encaminhamento por robô e acompanhamento público por protocolo.
