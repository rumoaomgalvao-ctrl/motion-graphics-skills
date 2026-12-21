---
name: pare-com-isso
model: opus
description: Produz vídeos da série @pare.com.isso (Ciência dos Vícios) na FORMA DEFINITIVA de 21/12/2026 — pack do Drive → roteiro travado com hash → composição só com a biblioteca src/efeitos (Remotion) → bateria de QA frame a frame → entrega versionada no Drive/GitHub — e aprende a cada execução (aprendizados.md). Use quando o usuário digitar /pare-com-isso, pedir "o próximo vídeo/lote do Pare com isso", "recompor/re-auditar o vídeo-modelo" ou qualquer produção do Ciência dos Vícios. NÃO usar para @absurdo.explicado (skill absurdo-explicado).
---

# /pare-com-isso — Ciência dos Vícios na forma definitiva

**Leia nesta ordem, sempre:** (1) este arquivo; (2) `aprendizados.md` (nesta pasta — erros já cometidos e como não repetir);
(3) no Drive, `forma-definitiva-novo-formato-2026-12-21.md` (é o documento que MANDA; em conflito de número vale o mais
exigente) e a instrução/pack da vez. O formato antigo (pcn/pci, V1–V75, lotes de 5, planilha
como fila) foi **cancelado e apagado em 21/12** — não restaure nada dele, nem de backups `.tar.gz` antigos.

## 0. Travas que nunca se quebram
- **Nada posta** no Instagram nem em fila. O Pare está PARADO até o Galvão aprovar um vídeo do novo formato no celular.
- **Roteiro travado**: confira o SHA256 do editorial e do TTS contra o pack ANTES de renderizar; divergiu → pare e avise.
  Mudar palavra/ordem/número/tag/voz = nova trava, novo hash, nova aprovação. Tempo da legenda pode ser ajustado
  (registrar em `timing.json → ajustes`), o texto não.
- **Narração paga**: não gerar nem gastar crédito sem autorização explícita do Galvão (quem gera, voz, custo).
  A voz de trabalho é a **Gemini TTS "Achird"** (aprovada pelo Galvão como voz de rascunho: "Pô, gostei bastante dessa voz").
- **Não inventar componente nem prop**: pack cita `<Componente props>` que existe em `src/efeitos`. Nome novo de spec
  → construir na biblioteca COM caso de aceite (`src/efeitos/tests/*.cases.tsx`) ou declarar alias de composição.
- **Nunca sobrescrever** arquivo no Drive: tudo versionado (`-vN-…`). Renomear só arquivo que você mesmo subiu.
- **Coluna de botões do Reels** (x ≥ 918 px entre y 900–1500): Galvão: "É muito importante que não tenha conteúdo nos
  botões". Vídeo CENTRADO (não empurrar para a esquerda). Plano parado: zero px ali; só câmera em movimento pode cruzar,
  e é declarado.
- Desvio não declarado reprova. Toda meta não atingida vai no relatório com número alcançado + motivo.
- Pergunte (AskUserQuestion) só quando faltar decisão do usuário (ex.: mensagem cortada no meio). O resto, decida e siga.

## 1. Onde fica tudo
| O quê | Onde |
|---|---|
| Projeto (código + assets, 430 MB) | GitHub privado **`rumoaomgalvao-ctrl/video-studio`** (branch `main`, push direto). Local: `/home/user/video-studio`. Container novo: `add_repo` → clonar → `npm ci`. |
| Biblioteca de efeitos | `src/efeitos` — `core/` (tokens, motion OKLab, alignment, fonts), `s0` legenda/áudio/loop, `s1` câmera/transições, `s2` atores/matéria (BrainRig, HandRig, Stages: PauseSplitStage/DualTrackRail, Metaphors, Signals, BodyStage, Matter), `s3` UI. README em `src/efeitos/README.md`. |
| Vídeo-modelo (template de vídeo) | `src/modelo/` — `VideoModelo.tsx`, `roteiro.ts` (EDITORIAL/TTS/PACK_SHA256), `editorial.txt`, `tts.txt`, `timing.json` (palavras da voz real), `index.ts` (composição `PareModelo20261220`). |
| Scripts do vídeo | `scripts/modelo/`: `render.mjs` (stills/video; `CRF=15` env), `pipeline.sh <versão> [declarados]` (master→QA→**portão**→entregáveis), `gate.py` (reprova = sai com erro), `audit.py`, `qa-denso.py`, `det.mjs`, `sync-legenda.py`, `medir-heroi.py`, `medir-legenda.py`, `entrega.py`, `narrar-gemini.py`, `alinhar.py`, `timing-voz.py`, `antes-depois.py`. |
| Scripts da biblioteca | `scripts/efeitos/`: `qa.mjs S0..S3 [filtro]`, `preview.mjs <id> <frames> [escala]`, `static-check.mjs`. |
| Entregas pesadas (> 7 MB) | `entregas/AAAA-MM-DD/` no repo (o conector do Drive não aceita > ~7 MB). |
| Drive — raiz | "Ciência dos Vícios" `1b1obxXZFHcCb1bOzeYExfZ-zejFgCjEb` |
| Drive — modelo/entregas | "Biblioteca de componentes - modelo" `1cyi1RqYkQKLiCbyOwdOuhG2oPVNCXZRL` (forma definitiva, instruções, pack do modelo, auditorias, entregas v4–v6) |
| Drive — folhas de arte | "Pare com isso · Folhas de elementos" (folhas 01–22; 17a/17b cérebro, 18 lata, 19 mão, 20 copo, 21 receptores, 22 ilha) |
| Drive — SFX | "Pare com isso · Biblioteca de SFX" `1y5PTW5qpL31t7CvU9-cSHcCa7Wm7GbZd` (+ subpasta "Sonniss GDC" `10uAy9NjtlGcok20zGaRzoSYFE69ZfkVl`) |
| Drive — backup | "Estúdio de vídeos · código e skills" `13G-8eNoHTznpxvDo_g6uAG8iRMorqPEh` — só `skill-pare-com-isso-AAAA-MM-DD.zip`. Os `skills-*.tar.gz`/`video-studio-src-*.tar.gz` ali são do formato antigo e do Absurdo: NÃO use para o Pare e NÃO suba novos (o agendamento do Absurdo lê o mais recente). |
| Python com faster-whisper | `/home/user/cbx-env/bin/python` (recriar em container novo: `uv venv --python 3.11 /home/user/cbx-env && /home/user/cbx-env/bin/pip install faster-whisper` ou via `uv pip`) |

## 2. Pipeline de um vídeo (o que funcionou na recomposição v6, 21/12)
1. **Varredura + leitura**: Drive (paginando até o fim), forma definitiva, pack, instrução, última auditoria. Conferir hashes.
2. **Voz**: rascunho Achird (`narrar-gemini.py` — gera 1 vez, recusa retake) → `alinhar.py` (faster-whisper) →
   `timing-voz.py` (`voiceOffsetFrames` 5, beats ancorados na 1ª palavra). Paga só com autorização.
3. **Composição**: copie `src/modelo` como template. Um beat = uma função; só componentes da biblioteca; `Fundo`/`Frame`
   são enquadramento. Números-alvo (seção 3). Toda transição tem receita (tipo+frames+easing+âncora).
4. **Iterar rápido**: `node scripts/modelo/render.mjs stills <f1,f2,…> 0.5 semLegenda` + grade de miniaturas; medir com
   `medir-heroi.py` (classes cerebro/lata/mao+manga/amarelo/terracota/ladder/receptores/vidro/ilha; `+` une classes).
5. **Biblioteca mudou?** caso de aceite novo + `qa.mjs` do componente; ao fim, regressão S0–S3 completa (em 2º plano,
   NUNCA dois `qa.mjs` ao mesmo tempo) e re-rodar com filtro os componentes alterados depois que ela começou.
6. **Bateria final**: `bash scripts/modelo/pipeline.sh vN` (render master CRF 15 + versão sem legenda → loudnorm −14 LUFS
   com vídeo copiado → audit 1 fps → qa-denso 10 fps → det/loop → sync legenda×fala → px da legenda → stills/painéis →
   capa → contact sheet → ffprobe/loudness/sha). O `gate.py` REPROVA sozinho o que sair da meta; mesmo aprovado, abrir
   os quadros de TODAS as transições e olhar (fantasma, corte de borda e cor da legenda o número não pega).
7. **Entregar** (seção 5) e **aprender** (seção 6).

## 3. Números da forma definitiva (checar todos, todo vídeo)
| Item | Meta | Como medir / como atingir |
|---|---|---|
| Herói | ≥55% alvo, 45% piso, já composto | `medir-heroi.py`; objetos sobrepostos → geometria (escala BrainRig: corpo ≈0,865×size, braços ≈0,925×size) |
| Frame 0 | ação + herói final + legenda ativa | latinha 62% só cabe INCLINADA 40° (em pé teria 1400 px); `openAt=-1`; legenda `continuous` |
| Metade inferior | nada vazio > 1 s | `qa-denso.py` (10 fps). O audit 1 fps cai no meio de dips: não confiar nele sozinho |
| Segundo morto | gap ≤ 30f | `qa-denso.py → maiorTrechoSemMudancaQuadros`; câmera parada no fim de beat é o culpado típico (adicione perna/drift) |
| Legenda | 76 px, piso 64, 2 linhas em vez de encolher | `shrinkFloorPx={72}`; 2 linhas ≤75 px (faixa y 0,72–0,82); `maxWidth` 756 (botões); `medir-legenda.py` |
| Sincronia | ±3f | `sync-legenda.py` + onset de energia (whisper prende a 1ª palavra em 0) |
| Legenda, cor | palavra ativa amarela #FFC300, inativas 0,45 | `highlightActive` (sem ele a ativa sai branca) |
| Sem fantasma | nunca 2 cenas sobrepostas nem quadro vazio | `cleanSwap` em ZoomThrough e ScaleDive; `dip` no BeatDissolve |
| Dissolve | 15f padrão, teto 27, sem fantasma | `BeatDissolve dip scaleFrom 1.03` (véu 55%, uma cena por vez) |
| ZoomThrough | 30–36f, contido | `maxScale` 1,1–1,3; âncora no herói; o que não é herói vai para trás no parallax |
| Travelling | pack pede 26f | biblioteca trava 30–60f → usar 30 e declarar |
| ColorState | OKLab, 60f | `space="oklab" frames={60}` explícitos; tiras 25/50/75% |
| Escada | 78%, rótulos ≥56 | `DualTrackRail` (`dimTo` 0,7 mantém degraus lidos) |
| Master | 12–20 MB, CRF declarado | `CRF=15` no Remotion ≈15 MB/38 s (sem recompressão dupla) |
| Loop | último = frame 0 | `det.mjs` (render, hash idêntico com legenda via `loopTailFrom`); no MP4 diff ≈0,35 é do H.264 |

## 4. Limites técnicos que já custaram tempo
- Drive connector: **> ~7 MB recusado**; `www.googleapis.com` desta sessão NÃO tem credencial de Drive. Master grande →
  GitHub `entregas/` + prévia ≤7 MB (2 passadas, ~1,3 Mbps) no Drive + declarar.
- Validações da biblioteca (não "consertar" sem motivo): TravellingStage 30–60f; ScaleDive stationScale 2,6–3,0;
  ZoomThrough maxScale 1,1–8 e âncoras A/B ≤2%; BeatDissolve > 36f exige `justify`; MusicBed −12…−20 dB;
  RecoveryLadder labelPx ≥48 e 4–6 degraus; PauseSplitStage mão ≥0,45/lata ≥0,42.
- Memória: nunca carregar os 1136 quadros 1080p na RAM (OOM, ~7 GB) — ler em fluxo e guardar só os pedidos.
- Cada `bundle()` copia `assets/` (~470 MB): os scripts apagam o bundle no fim; ENOSPC → apagar `/tmp/remotion-webpack-bundle-*`.
- Elementos grandes escalam junto efeitos internos (arcos de som, halos): limite o raio (já feito em IconDrawOn/PauseSplitStage).
- SFX: sonniss.com tem Cloudflare (403); **espelho oficial `ftpmirror.your.org/pub/misc/sonnissAAAA/individual/`** (2016–2020)
  baixa arquivo solto. SfxMint: 3 sons/dia. Radio Browser = rádios ao vivo, sem licença de reuso (não serve).
  ElevenLabs: sem créditos. Licença Sonniss: uso comercial ok, sem atribuição, proibido redistribuir/treinar IA.

## 5. Entrega (padrão da pasta "Biblioteca de componentes - modelo")
`<base>-vN-<sufixo>.mp4` (ou prévia ≤7 MB + master no GitHub), `capa-<base>-vN.png` (frame 0), `contact-sheet-1fps-vN.jpg`,
`stills-vN-<sufixo>.zip` (início/meio/fim de cada beat + frame 0×final), `qa-paineis-vN-<sufixo>.zip`,
`codigo-video-modelo-vN-<sufixo>.zip` (`git archive` do commit), `relatorio-…-AAAA-MM-DD.md` com: hashes conferidos,
master (CRF/bitrate/tamanho/duração/res/fps/LUFS), as correções uma a uma, % do herói por beat com frames reais,
resolução de nomes novos, receita de cada transição, sincronia, QA, **desvios declarados** e lista exata de arquivos.
Upload: `create_file` com `base64Content "sha256:<hex>:<caminho>"` + `disableConversionToGoogleType`. Commit+push no repo.
Resposta ao usuário: nomes EXATOS dos arquivos devolvidos + o que não foi possível e por quê.

## 6. Aprender consigo mesmo (obrigatório ao fim de TODA execução)
1. **Auditar o resultado final contra a seção 3** (tabela inteira) e contra o pedido do usuário — não só "renderizou".
2. **Registrar em `aprendizados.md`** (no topo, data): o que quebrou, causa, correção, regra nova; e a linha de
   métricas da execução (herói mínimo, metade inferior máx. vazia, gap máx., sync, MB, testes da biblioteca).
3. **Promover**: regra que apareceu 2× ou que custou > 1 ciclo de render vira linha da seção 3/4 deste SKILL.md;
   script feito à mão que funcionou vira arquivo em `scripts/` e entra na seção 1.
4. **Sincronizar as 3 cópias da skill** e salvar: `video-studio/.claude/skills/pare-com-isso` (commit+push `main`),
   `/root/.claude/skills/pare-com-isso`, `motion-graphics-skills/.claude/skills/pare-com-isso` (branch de trabalho), e
   zip da pasta no Drive "Estúdio de vídeos · código e skills" (`skill-pare-com-isso-AAAA-MM-DD.zip`).

## 7. Execução agendada diária ("Ciência dos Vícios diário", 13h07 BRT, sessão nova a cada dia)
Roda sozinha, sem ninguém olhando. Objetivo: trabalhar no que o Galvão deixou no Drive e melhorar esta skill. Passos:
1. **Restaurar**: se `/home/user/video-studio` não existir → `add_repo` `rumoaomgalvao-ctrl/video-studio` → `git clone` em
   `/home/user/video-studio` → `npm ci`. Já existe → `git pull`. Copie `.claude/skills/pare-com-isso` para
   `/root/.claude/skills/`. Leia este SKILL.md, `aprendizados.md` e `estado-agendamento.json`.
   Clone falhou? Baixe o `skill-pare-com-isso-*.zip` mais novo do backup, faça só a varredura (passo 2) e avise no fim
   que o repositório não estava acessível.
2. **Varredura**: liste a pasta "Biblioteca de componentes - modelo" inteira (paginando) e a raiz "Ciência dos Vícios".
   **Arquivo novo do Galvão** = id fora de `estado.tratados` e não criado por este conector (no `search_files`,
   `canEdit`/`canTrash` = false; nossas entregas têm true). Leia cada um INTEIRO.
3. **Decidir** (um caminho só):
   - **Instrução/auditoria nova** (INSTRUCAO-*, auditoria-*, reauditoria-*, correções) → execute-a pelo pipeline (seção 2),
     QA completo (seção 3), entregue versionado (seção 5, próximo `-vN`).
   - **Aprovação** ("aprovado", APROVADO-*) → registre em `estado.situacao`; se houver pack de vídeo novo, produza-o;
     senão, só registre e avise que está pronto para o próximo pack.
   - **Pack novo de vídeo** (pack-*) → só produza se o modelo já estiver aprovado (`estado.situacao`); senão avise que
     está esperando aprovação e não renderize.
   - **Nada novo** → não renderize. Faça a manutenção barata: `npx tsc --noEmit` + `npm run efeitos:check`; se quebrar,
     corrija só o que quebrou, com teste. Sem mudança → não commita nada.
4. **Travas** (seção 0) valem igual: nada posta, nada de narração paga/crédito, roteiro com hash, nada sobrescrito no Drive.
   Dúvida que só o Galvão resolve → não adivinhe: registre a pergunta no relatório/notificação e pare naquele ponto.
5. **Aprender** (seção 6) se houve trabalho; acrescente os ids tratados em `estado-agendamento.json`; commit + push `main`.
   Suba o zip da skill no backup só se a skill mudou. (A cópia em `motion-graphics-skills` só se o repo estiver na sessão.)
6. **Avisar**: `PushNotification` com 1–3 linhas: o que achou, o que fez, nomes exatos do que subiu, o que espera dele.
