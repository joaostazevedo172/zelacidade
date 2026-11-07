# Roteiro do vídeo (até 5 minutos) — ZelaCidade

> Publicar no YouTube como **Não listado** e colar o link no README e no final do PDF.
> Antes de gravar, deixe abertos: API (`uvicorn`), front (`npm run dev`), Mosquitto, ponte MQTT,
> e um terminal pronto com o comando do simulador. Rode `python scripts/popular_banco_demo.py` para o painel ter histórico.

| Tempo | Quem | Tela | Fala (resumo) |
|---|---|---|---|
| 0:00–0:10 | Miriã | Câmera ou slide com o nome do grupo | "Somos o grupo **Sinapse Urbana** e **QUERO CONCORRER**." |
| 0:10–0:40 | Miriã | Slide do problema (números do SP156) | O problema: cerca de 45 mil contatos por dia no SP156, relatos duplicados, fila sem critério de risco e alagamentos. Quem é afetado. ODS 11, 9 e 16. |
| 0:40–1:05 | João Pedro | `docs/img/arquitetura.png` | A solução em uma frase e a arquitetura: React → API FastAPI → IA (LGPD, NLP, visão) → prioridade → RPA; sensores ESP32 → MQTT → autoencoder/LIF. |
| 1:05–2:05 | João Pedro | App > Relatar | Clicar em "Exemplo 2": a prévia da IA mostra categoria, urgência e o aviso de dados pessoais. Trocar por um relato de buraco, anexar `asfalto_04.jpg`, enviar. Mostrar o protocolo, o escore explicado por componente, o CPF removido e a análise da foto. |
| 2:05–2:30 | Miriã | Acompanhar | Linha do tempo do protocolo e trilha de auditoria. Mostrar que a foto salva está anonimizada (sem EXIF, rostos desfocados). |
| 2:30–3:25 | Miriã | Terminal + Painel | Rodar `python -m src.iot.simulador_sensores --a-partir 2026-10-03T16:30 --velocidade 1200`. Mostrar a ponte imprimindo "spike" e depois "ALERTA → solicitação ZC-…". No painel: o gráfico dos sensores subindo e a solicitação **IoT P1** no topo da fila. Explicar o LIF (0 disparo falso × 10–13 do limiar simples) e o autoencoder. Mostrar o Wokwi rapidamente (se der). |
| 3:25–3:55 | João Pedro | Terminal + pasta `data/rpa_saida` | Rodar `python -m src.backend.rpa_bot`. Abrir o ofício gerado para Drenagem e o e-mail da caixa de saída. Mostrar no painel que os status passaram para ENCAMINHADA/ESCALADA. |
| 3:55–4:20 | João Pedro | Painel > reclassificar + aba Privacidade | Revisão humana: o gestor corrige a categoria (fica auditado). Página de transparência LGPD. |
| 4:20–4:45 | Miriã | `pytest -v` + `docs/img/*.png` | Testes 27/27. Resultados: NLP 92,9% no holdout manual, visão IoU 0,91, alertas 35–70 min antes. Dizer que as bases são **simuladas** e citar as limitações. QUBO quântico como exploração. |
| 4:45–5:00 | Miriã | Slide final | Impacto e como medi-lo (tempo de resolução, % no prazo, duplicados evitados, antecedência dos alertas). Agradecimento. |

**Dicas:** grave em 1080p, aumente o zoom do terminal, corte as esperas na edição e confira se o vídeo tem **no máximo 5:00**.
