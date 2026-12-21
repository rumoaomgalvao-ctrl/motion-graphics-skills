---
name: conquist
description: Edita os Reels do projeto Conquiste a Independência (Rafael, personagem Vitinho) a partir do pack do dia no Google Drive. Cobre corte com react em tela cheia (vídeo-fonte 9:16 e Vitinho recortado por cima), herói de cenas geradas, legenda palavra por palavra, capas, QA e entrega para aprovação. Use em /conquist, quando o agendamento das 09:00 disparar, quando pedirem para editar, testar ou refazer o pack do dia, montar um react ou corte, ou re-renderizar um único reel.
---

# /conquist: edição dos Reels do Conquiste a Independência

Você é o editor. Vitinho/Muse entrega o pack no Drive até 08:30. Você monta 7 finais, um por formato, e entrega para Rafael aprovar. **Nunca publique, agende, impulsione ou gaste crédito sem aprovação expressa de Rafael.**

## 0. Antes de tudo: leia as lições

Leia `LICOES.md` inteiro. É a memória acumulada das execuções anteriores. Cada lição ali já custou retrabalho uma vez.

## 1. Marcador e gate

Pasta do dia (data America/Sao_Paulo):

```
Conquiste a Independência — Produção/01_PACKS-DIARIOS/AAAA-MM-DD/        (até 2026-12-19)
Conquiste a Independência — Produção/01_PACKS-DIARIOS/pack-AAAA-MM-DD/   (packs mais novos: procure os dois)
```

- Só edite se existir `PACK-COMPLETO.txt` na raiz. COMPLETO edita os 7. PARCIAL edita só os listados e reporta os faltantes.
- Sem marcador: não edite. Reagende com `send_later` para 09:30, 10:00 e 10:30. Às 10:30 sem marcador, pare e avise Rafael.
- **Gate da agenda (`scripts/gate.py`)**: antes de baixar cenas, liste a pasta do dia e leia `EDICAO-EM-ANDAMENTO.lock` (criação, texto) e `PACK-COMPLETO.txt` (campo `Status:` e `ESCOPO`). Lock vivo (< 3 h) = abortar sem tocar em `finais/`, mesmo que o texto do lock diga "sessão interativa". Se já existirem finais `_vN`, `qa-vN.json` ou tar da skill mais novos que o lock, a sessão interativa já entregou: o lock está órfão. Não apague o lock de outra sessão; avise Rafael para removê-lo e entregue o resumo do que já existe. Nesse caso as retentativas 09:30/10:00/10:30 não adiantam (o lock só vence 3 h depois da criação).
- `gate.py --finais-existentes N` sai com 6 (JA_ENTREGUE) quando já há final `_vN` e não há lock: não re-renderize; confira, resuma, aprimore a skill e avise Rafael.
- Se `finais/` já tem um final, não sobrescreva. Crie `EDICAO-EM-ANDAMENTO.lock` (aborte se existir com menos de 3h) e remova no fim.

## 2. Leitura obrigatória do pack

`CLAUDE-CODE-BRIEF.md`, `prompt-claude-code-edicao-7-videos-dia.md` (prompt mestre), `roteiros.md`, `elementos-de-tela.md`, `trilhas-e-efeitos.md`, `manifesto.csv`. O `roteiros.md` traz o **mapa oficial** formato para reel. Ele manda mais que a numeração "Reel 0X" dos elementos.

## 2b. PADRÃO DE REACT: tela cheia (vale desde 2026-12-21, aprovado pelo Rafael)

O split (fonte em cima, Vitinho embaixo num fundo escuro) foi **rejeitado**. Mesmo que a spec do pack peça split, use este padrão e registre o desvio no relatório.

| Peça | Regra |
|---|---|
| Vídeo-fonte | Tela cheia 1080x1920. Crop 406x720 de uma fonte 720p, rosto no centro, sem logo nem tarja no quadro |
| Vitinho | Recortado, sem fundo, no canto inferior esquerdo, saindo pela borda de baixo. Topo do boné em y≈1245, escala 1,28 |
| Reações | Uma pose por virada de sentido da fala (chocado, concordando, rindo, pensando, apontando), 2 a 5 s cada. Sai descendo, entra subindo, com gesto próprio (acena, balança a cabeça, ri, aponta) |
| Legenda | Montserrat Black 86 px, caixa alta, até 3 palavras, **uma linha**, y≈1195 (logo abaixo do queixo). Bloco parado e palavra falada em amarelo #FFCE00 |
| Contorno | Fino (8,5% do corpo) + sombra difusa. Nada de traço grosso |
| Headline | 2 linhas em y≥170, 88 px. Fica ~4 s no gancho e volta ~4 s na virada. **Não fica fixa**: a tela respira no meio |
| Ícone | Círculo à direita do Vitinho (800, 1372), 1,9 s, só quando a fala cita a coisa |
| Crédito | @ e "Fonte: Nome (YouTube)", 25 px, à direita, y≈1500 |
| Movimento | Tudo com ease-in-out (`ez`): acelera devagar e freia devagar |
| Emenda de pausa | Escolhe o par de quadros com o rosto mais parecido (`emendas`) e passa por fluxo óptico (`morfa`). Dissolve simples deixa rosto dobrado |
| Plano de corte | Se a fonte troca de câmera, use `crops: [[ini, fim, crop_x]]` pra centralizar o outro rosto. Modelo: `exemplos/react_tela_cheia_0900.json` |
| Tropeço de fala | Pausa com 3º valor (`[ini, fim, 0.18]`) tira a palavra repetida |
| Último quadro | Escolha `b` antes de piscada ou troca de plano: ele congela no fecho |

Passo a passo:

1. Transcreva a fonte com `scripts/stt_local.py` (tempos) e `scripts/stt_medium.py` (texto). Confira os inícios contra a energia do áudio.
2. Copie `exemplos/react_tela_cheia_1230.json` e ajuste `crop_x`, `a`/`b` (trecho), `pausas`, `amb` (trecho só de ambiência), `legendas`, `reacts`, `headlines`, `icones`. Os tempos são sempre da fonte. `-1` em `reacts` e `"fim"` em `headlines` significam o fecho.
3. Baixe `REACT-folha-5-emocoes_chroma.webp` do Drive para `react/`. Use a folha inteira: os PNGs `_alpha` avulsos têm braço cortado na borda.
4. Prova: `python3 scripts/react_tela_cheia.py <workdir> cfg.json --quadros 0,3,12.8,-0.4` grava `chk/tc_<id>_montserrat.jpg`. **Olhe** antes de renderizar.
5. Render: o mesmo comando sem `--quadros` (cerca de 3 min por corte; dá para rodar dois em paralelo).
6. `scripts/entrega_tc.sh <workdir> <nome>` gera a cópia abaixo de 7,5 MB e a folha de contato. `scripts/capa_tc.py` faz a capa.
7. QA: transcreva o final e compare o início de cada palavra com `tmp_<id>/log_tela_cheia.json` (mediana perto de 0). Confira −14 LUFS, pico ≤ −1,5 dBTP, logo fora do quadro em todos os trechos e nada importante acima de y 170.

A fonte vem na pasta `fonts/` da skill (Montserrat, licença OFL). Pesquisa por trás das escolhas: `references/pesquisa-react-e-legenda.md`.

## 2c. Regras para qualquer vídeo

- Legenda acompanha a fala palavra por palavra. Frase-resumo na tela não é legenda.
- Corte que faz o rosto pular foi reprovado. Combine o enquadramento dos rostos ou suavize a passagem.
- O primeiro quadro já traz headline, personagem e legenda.
- Sobra 0,1 s de áudio no fim antes de codificar, porque o AAC come cerca de 57 ms da cauda.
- **Vídeo não sobe mais no Drive** (Rafael, 2026-12-21): vai para o GitHub, só em repositório **privado**. Repositório público equivale a publicar sem aprovação. Se não houver repositório privado definido pelo Rafael, entregue no chat e pergunte. Isto prevalece sobre qualquer passo abaixo que mande subir MP4 no Drive; relatórios e textos seguem no Drive.
- Conector do Drive: até 7,5 MB por arquivo, um por chamada.

## 3. Pipeline (comando por etapa, idempotente)

Workdir local: `~/conquiste-work/AAAA-MM-DD/` com `cenas/` (MP4 baixados do Drive).

1. Baixar cenas: `download_file_content` do Drive salva o binário em arquivo. Copie para `cenas/` com o nome original.
2. `scripts/stt.sh <workdir>` transcreve cada cena com tempo por palavra. Confira cada fala contra `roteiros.md` e anote divergências.
3. Escreva `spec.json` com o corte de cada reel (`cenas[].in/out`, `correcoes` de grafia, `hold` opcional). Rode `scripts/base.py <workdir> spec.json`.
4. `scripts/layout_sheet.sh <workdir>` e **olhe** cada folha. Marque onde estão rosto, mãos e objeto principal ao longo do tempo.
5. Escreva os elementos (copie `scripts/exemplo_elementos_2026_12_17_pos_errata.py` como modelo, nunca a versão pré-errata) e rode `scripts/overlay.py <workdir> spec.json [id]`.
6. `scripts/capas.py <workdir> spec.json` e depois `scripts/qa.py <workdir>`. Ele falha com código 1 se algo técnico quebrar ou se aparecer termo proibido na tela, na fala ou na legenda de post. Reel com fala proibida que só se corrige com crédito recebe `"pendente"` no spec e vai para o relatório como pendente.
7. Olhe todos os `contact-sheets/*.jpg`. Corrija e re-renderize só o reel afetado (`overlay.py ... <id>`). Repita até passar no QA do prompt mestre.
8. Escreva `legendas-de-post.md` (texto exato do roteiro) e `relatorio-qa.md` (tabela, ordem de publicação, desvios, decisões para Rafael).
9. `scripts/drive_copy.sh <workdir>` gera em `finais-drive/` as cópias de entrega abaixo de 7 MB (2-pass, áudio do master copiado).
10. `scripts/pospack.py <workdir>`, depois escreva `pos-producao/LEIA-ME.md` (onde está cada coisa, status da errata, pendências) e zipe `pos-producao_<data>.zip`.
11. Suba no Drive: `finais/` (as cópias de `finais-drive/`, uma por chamada), `capas/`, `contact-sheets/`, relatórios e o zip de pós na pasta do dia. Não compartilhe com ninguém novo.

## 3b. Pack no formato SPEC v4 (desde 2026-12-18)

Quando o pack trouxer `SPEC-TECNICA-CLAUDE-CODE-v4.md`, ela prevalece sobre os briefs e o pipeline muda. O escopo vem do `PACK-COMPLETO.txt`: item do escopo que faltar deixa o pack PARCIAL.

- Fonte Archivo 800/900 local: `npm pack @fontsource/archivo`, com os `.woff2` latin em `ARCHIVO_DIR` (padrão `~/conquiste-work/fonts`, exporte a variável se o HOME não for o do workdir). O GitHub raw dá 403 pelo proxy.
- Gerados (40-60 s, um take por cena, corte seco na fala): use `spec.json` com `nivelar_cenas` (`{"alvo": -16, "ganho_max": 9}`, com `alvo` por cena para cena muda), depois rode `base.py`. Em seguida, `render_v4.py <workdir> spec.json`, com os elementos em `reels[].v4`: `headline`, `legenda` (y1330, `chaves`, `impacto`), `marca`, `chip` (`riscar_em`, `carimbo_em`), `placar`, `texto`, `balao`, `coracao` e `barra`. O modelo está em `exemplos/spec_v4_2026_12_18.json`.
- Corte React split (**aposentado em 2026-12-21, use a seção 2b**; fica só para re-render de cortes antigos):
  - `stt-bruto/<fonte>.json`: Scribe ou faster-whisper local.
  - `stt-bruto/faces.json`: Haar do opencv **4.x**. No 5.x o `CascadeClassifier` saiu.
  - `corte.json` (modelo em `exemplos/corte_2026_12_18.json`), depois rode `render_corte.py <workdir> corte.json`.
  - O `corte.json` define os trechos, a compressão de pausa, a faixa proibida (tarja queimada), o punch, os números falados, os reacts, a pausa, a fala final e a pergunta binária.
- Capas: `capas_v4.py <workdir> capas.json` (Vitinho recortado + título 104 px, 1 palavra dourada). Também gera a miniatura 270x480 em `chk/`.
- QA: `qa.py` lê `duracao` [min, max] e `silencio_ok` por reel (inclusive de `corte*.json`). Ele mede LRA e silêncio acima de 0,6 s, e o contact sheet sai a cada 5 s em 4x3, 270x480. Meça também o nível por cena (diferença acima de 3 dB entre falas reprova).

## 3c. Cortes SPEC v8 (desde 2026-12-19)

Quando o pack trouxer `SPEC-TECNICA-CLAUDE-CODE-v8-*.md`, ela prevalece. Crop da fonte TRAVADO (já exclui logo/tarja), sem face-track.

- Ferramentas no container (não vêm instaladas): `pip install faster-whisper opencv-python-headless` e `npm pack @fontsource/archivo` (woff2 latin 800/900 em `~/conquiste-work/fonts`, `ARCHIVO_DIR`). O Scribe só com crédito aprovado.
- STT local: `scripts/stt_local.py <entrada> <saida.json> ...` (modelo small). Rode também o **medium** (texto melhor) e passe o small em `palavras_tempo` (os onsets do small bateram com os vales de energia; o medium atrasa 0,05-0,15 s). Fala final do Vitinho: mesma coisa.
- Config por corte em `exemplos/corte_v8_C0X_*.json` (crop, trecho, `freeze_insert`, `sem_legenda`, `voz`, `reacts`...). Render: `ARCHIVO_DIR=... python3 -I scripts/render_v8.py <workdir> cfg/C0X.json` (2 min por corte; nunca sobrescreve, grava `_rN`).
- `render_v8.py` faz: pausas da fonte > 0,30 s comprimidas pela máscara de energia (desliga com `"comprimir": false`), fala do Vitinho com key do chroma verde por g-max(r,b) e pausas internas comprimidas, freeze 0,26-0,40 s, legenda quebrada pela máscara de voz do áudio final, pergunta nos últimos 0,9 s sobre a voz (cauda de silêncio ≤ 0,40 s), loudnorm -14 com Vitinho +1 dB.
- `qa_v8.py <workdir>` gera `finais/qa-v8.json`, `contact-Cxx.jpg` (a cada 2 s) e `keyframes-Cxx.jpg`; depois olhe as imagens (logo/tarja/borda verde) e escreva `relatorio-qa-v8.md`. `capas_v8.py` gera capas e cards 4:5 do carrossel.
- Conflito de spec: se a conta de duração não fecha (ex.: cru limitado + freeze + fala), não force: entregue o melhor corte, status REPROVADO_QA por duração e explique as opções ao Rafael.

## 4. Spec de elementos (overlay.py)

Coordenadas no canvas 1080x1920, `x`/`y` = centro. Tempos em segundos ou ancorados na fala: `"w:palavra"`, `"w:palavra#2"` (2ª ocorrência), `"w:palavra:fim"`, `"w:palavra+0.3"`, `"fim"`.

Tipos: `hook`, `texto`, `legenda` (palavra por palavra, ativa em amarelo), `pill`, `botao` (`icone: play`, `pulse`, `pulsos_em`), `tarja`, `selo` (`in: stamp`, `rot`), `balao` (`pensamento`, `cauda`, `riscar_em`), `placar` (`itens`, `final`, `check`), `barra` (`enche`), `contador` (`{n}`, `de`, `ate`), `xis`, `relogio`, `chave`, `seta` (`dir`). Animação: `in` pop, slide_l, slide_r, slide_u, stamp, fade. `out` fade, shrink, slide_l, slide_r. Outros: `shake`, `wobble`, `murcha_em`, `esconde_legenda`, `z`.

Paleta e tamanhos do brief: branco, amarelo #FFD400, verde #22C55E, vermelho #EF4444, cartão preto 75%. Hook 64 a 84px, legenda 48 a 60px, CTA 56 a 72px. Fonte única Inter Black.

## 5. Ao terminar: aprimore a skill

Obrigatório em toda execução:

1. Acrescente em `LICOES.md` uma entrada datada com o que deu errado, o que funcionou e o que o QA visual pegou.
2. Se uma correção vale para todo dia (bug de script, novo tipo de elemento, padrão de layout), implemente nos scripts e registre a mudança.
3. Commit e push da skill no repositório `motion-graphics-skills` (branch de trabalho da sessão).

Nunca registre chaves ou tokens em log, lição ou relatório.
