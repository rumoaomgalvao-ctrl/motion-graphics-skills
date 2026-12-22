# Aprendizados — /pare-com-isso (mais novo no topo)

Formato de cada entrada: data · tarefa · métricas finais · o que quebrou → causa → correção → regra.
Ao fim de cada execução: acrescente uma entrada e promova ao SKILL.md o que se repetir (seção 6 do SKILL.md).

---

## 2026-12-21/22 — sete vídeos numa noite (4 de Natal + episódio, roda, doce)
- O que mais economizou: cenas prontas em `cenas.tsx`; cada vídeo virou uma lista de ~12 cenas curtas. Peças novas entram antes, com teste.
- Objeto fino e alto (taça) deixa a metade de baixo vazia mesmo sendo "herói": o cérebro pequeno ao lado, olhando, resolve e conta a história.
- Retângulo girado (foto) entra na coluna de botões pela PONTA: largura ≤ 690 px centrada em x 0,46.
- Mão em repouso desce ~150 px abaixo do pulso: em y ≥ 0,60 ela encosta na legenda.
- Mão por cima do rosto do cérebro no final: a mão barra o OBJETO, nunca tapa o ator.
- Três `render.mjs` ao mesmo tempo às vezes saem com código 13 (não é erro do vídeo): no máximo 2.
- 1ª rodada do portão: 1 de 7 aprovado. Motivos: metade de baixo vazia (5), cena parada (3), botões (3), legenda (3), master leve (2, resolvido
  com `src/videos/<slug>/crf`). Antes do render, perguntar de cada cena: o que há embaixo? o que se move? As duas perguntas evitam quase tudo.
- Final com tela apagada morre: o ator tem de estar lá reagindo.
- Dois LiquidFill na mesma cena trocavam o recorte (id igual): id agora leva a posição.

## 2026-12-21 (22h) — auditoria do primeiro pack de Natal
- O pack vem revisado por outro assistente e com hash, mas ainda precisava de reescrita: frases de 11 a 12 palavras, sem batidas, sem "Repare", a
  mesma dica em dois vídeos e um fato sem fonte (contar doses pelo nível do copo). Procurar sempre esses quatro defeitos.
- O pack estava na RAIZ do Drive, não na pasta do modelo. Varrer a raiz.

## 2026-12-21 (noite) — primeiros vídeos novos: `onda` e `vibra`
- **Gosto do Galvão**: preferiu estes roteiros aos dos packs. O que têm: começam com a cena no corpo de quem vê, "mas" em ~4 s, três
  batidas curtas, "Repare:", um passo simples e final que devolve a escolha ("... é você"). Virou a seção 1a.
- Conferir fonte ANTES da voz: Bowen e Marlatt (2009) mostra menos cigarro, não menos vontade; a queda da vontade veio de outro estudo.
- **O portão reprovou os dois na 1ª volta e estava certo em 3 itens**: tanque e receptores entravam na coluna de botões pelo push-in
  (largura parada ≤ 0,68 W para objeto quase centrado), mão parada 37 quadros, tela apagada parecia quadro vazio (virou lua).
- **E errado em 1**: o whisper adianta a palavra depois da pausa e às vezes emenda frases. Agora: sequência comum, energia da voz pura
  e segunda escuta do trecho, tudo escrito no `sync.json`.
- Legenda larga encostava na borda (fitText mede ~3% a menos): folga de 3,5% na biblioteca.
- Fecho do loop com cenas de tamanhos diferentes dava fantasma: `LoopMirror dip`.
- Imagem contra o texto: em "quem não vai com ela é você" o cérebro descia com a onda. Ler quadro × frase pega; número não pega.
- Voz de 114 palavras deu 44,9 s, no limite. Teto prático: 112.
- Tempo: dois vídeos em paralelo ≈ 4 min por render + testes. Olhar a folha de quadros (10 s) ANTES do render evita refazer.

## 2026-12-21 (v7) — revisão de erros e do código do vídeo
- **A v6 foi entregue com a palavra ativa BRANCA** (a forma definitiva pede #FFC300): `highlight` só pintava `emphasis`.
  Causa: conferi o prop, não o pixel. Regra: toda exigência de cor/posição se confere no QUADRO renderizado.
- **Fantasmas em ZoomThrough (6,5 s) e ScaleDive (12,2 e 13 s)**: só o BeatDissolve tinha sido corrigido. Regra: defeito de
  transição se procura em TODAS as transições da biblioteca. Correção: `cleanSwap` (45% → corte → 45%).
- 1ª versão do `cleanSwap` ia a 0% e criava quadro vazio: o piso é 45%.
- Cérebro cortado na borda esquerda no zoom: âncora do zoom perto da borda que precisa ficar (x 0,15) e parallax `depth` 0,1.
- Onda de som sem som vira linha pontilhada morta: some com `OndaDoEstalo` (26f + 14f).
- **O pipeline dizia OK sem comparar nada** e tinha pasta temporária fixa da sessão (quebraria no agendamento): agora `gate.py`
  sai com erro, versão é parâmetro obrigatório, temporários em `mktemp`, QA denso lê em fluxo.
- Antes de apagar vídeo antigo, conferir a planilha: V60–V85 ainda estavam programados na publicadora.
- Métricas v7: metade inferior 0,23 s; gap 15f; sync 106/106; 14,51 MB; −14,0 LUFS; biblioteca: 12 casos dos 3 componentes alterados.

## 2026-12-21 (noite) — limpeza do formato antigo + agendamento novo
- Pedido do Galvão: "apaga tudo que a gente tem de formato antigo". Apagados do repo: `src/pci`, `src/pcn`, `scripts/pci-*`,
  `scripts/pcn-*` (menos `pcn-voz-local.py`, que o Absurdo usa com `--serie abs`), `assets/pci`, `assets/audio/pc[in]-*`
  e as pastas `pare-com-isso-lote*` do `Root.tsx`. `tsc` verde depois.
- O agendamento antigo restaurava `skills-*.tar.gz` do Drive e mandava fazer lotes de 5 com voz local → **trocado**: agora
  clona o GitHub e segue a seção 7 do SKILL.md. Regra: o agendamento só chama a skill; o "como" mora na skill (que se
  atualiza sozinha), não no texto do agendamento.
- O Absurdo dependia da seção "VOZ LOCAL" desta skill → movida para `absurdo-explicado/voz-local.md`. Nunca apagar algo
  de que outra série depende sem mover antes. Os `.tar.gz` antigos do backup ficam (o agendamento do Absurdo lê o mais novo).
- Conector do Drive só apaga o que ele mesmo criou (`canTrash`); pastas Lote 6–17, planilha e os .md do Galvão ficam.

## 2026-12-21 · recomposição v6 do vídeo-modelo (17 correções da forma definitiva)
**Métricas finais:** herói mín. 45,3% (lata do palco, piso dela 42%) / heróis de beat 56,7–81,3% · metade inferior vazia
máx. 0,3 s · gap máx. 15f · sync 106/106 ±3f · legenda 73–76 px (30/41 em 76) · master 15,17 MB CRF 15 · −14,0 LUFS ·
biblioteca 138/138 · loop idêntico no render.

O que quebrou e a regra que ficou:
1. **Upload do master (15 MB) falhou** → conector do Drive limita ~7 MB e googleapis não tem credencial de Drive →
   master no GitHub `entregas/AAAA-MM-DD/`, prévia ≤7 MB no Drive, declarar. *Testar o upload ANTES de gerar o resto.*
2. **Latinha 62% + cérebro 55% não cabem lado a lado** (117% da largura; lata em pé = 1400 px) → lata inclinada 40°
   (bbox 62%) por rotação de plano na composição. *Fazer a conta de geometria antes do primeiro render.*
3. **Arcos de som e halo cresceram com a lata** e saíram da zona/quadro → raio limitado no componente.
   *Efeito interno de componente grande sempre com teto em px.*
4. **Arco amarelo sobre o rosto do cérebro no frame 0** → ordem do parallax: herói na camada da frente.
5. **ZoomThrough ×8 "estourado"** → `maxScale` (1,12); com âncora no cérebro ele não sai do quadro.
6. **Dissolves com fantasma** → `BeatDissolve dip`; véu a 100% deixava a tela vazia → véu 55%.
7. **Audit 1 fps acusou "metade inferior vazia"** em pontos médios de dip → `qa-denso.py` a 10 fps decide (regra é > 1 s).
8. **Degraus percorridos sumiam (opacidade 0,45)** e B11 parecia vazio 2,8 s → `RecoveryLadder dimTo` (0,7 na trilha dupla).
9. **Câmera de B11 empurrava o degrau de baixo para a faixa da legenda** → zoom com o degrau de baixo FIXO
   (cy ≥ 0,72 − 0,215/s).
10. **Segundo morto de 31f** no fim de B11 (câmera parou) → 3ª perna de travelling até a entrada do B12.
11. **Legenda encolhia até 65 px** em 1 linha → `shrinkFloorPx 72`: quebra em 2 linhas (≤75 px) em vez de encolher.
12. **"Hold mudo" de 0,9 s no fim e frame 0 sem legenda** → `CaptionMetronome continuous` + `loopTailFrom` (última = frame 0).
13. **Sync: "O" e "Com" 4f adiantados** (whisper + energia concordaram) → ajuste no `timing.json` com registro em
    `ajustes`. Whisper sempre põe a 1ª palavra em 0 → conferir pela energia.
14. **Medição por cor confunde objetos sobrepostos** (cérebro "76%" no frame 0) → medir pela geometria nesses beats.
15. **OOM ao carregar todos os quadros** → leitura em fluxo (`entrega-v6.py`).
16. **Validação que eu mesmo criei barrou o valor certo** (maxScale ≥1,2) → ajustar o piso com motivo, não contornar.
17. **TravellingStage pede 30f mínimo**; beat de 39f (B03) só mostra a lata ~13f antes da viagem → declarar.
18. **Elementos encostando na coluna de botões** (ilha 1,16×, receptores 1,12×, ECG 76%, trilhas 78% centradas) →
    centrado, largura ≤70% e borda direita ≤0,85 na faixa y 0,47–0,78. *Medir botões com o QA denso a cada render.*
19. Regressão em 2º plano rodou com código antigo para componentes alterados depois → re-rodar com filtro no fim.
20. Mensagem do usuário cortada ("o nome deve ser…") → perguntar o nome antes de criar/renomear (não adivinhar).

## 2026-12-21 · Sonniss / bancos de som
- sonniss.com e o .torrent: 403 Cloudflare (não contornar). Espelho `ftpmirror.your.org/pub/misc/sonnissAAAA/individual/`
  funciona e tem arquivo solto (sem baixar zips de GB). Achado: Qbsound "Tin Cola Open 02" = latinha real.
- Radio Browser: só rádios ao vivo; não é fonte de SFX.

## 2026-12-21 · revisão de coerência (v5) e redesenho das folhas 17–22 (v4)
- Coerência: cada beat conferido palavra a palavra contra a imagem (ex.: chave não encaixa em "zero goles"; lata recua
  só em "não a bebida"; o mesmo estalo em "o som volta"). Fazer essa leitura em TODO vídeo, não só QA técnico.
- Redesenho: amostrar as cores das folhas (pixel) antes de desenhar; paleta de personagem `CHAR` em tokens.ts.
- Antes/depois: worktree do commit anterior (`git worktree add … <commit>` + `cp -al node_modules`) para renderizar o "antes".

## 22/12/2026 · v2 dos sete: história em vez de aula (pedido do Galvão)
- **Roteiro é cena, não explicação.** Alguém quer algo, algo atrapalha, algo muda. O final responde à PRIMEIRA cena; nunca terminar em conselho. Proibido repetir o molde "Repare → Hoje, faz X → vai … de novo" em dois vídeos do mesmo lote. Conferir a linha do tempo (o apagão pulava de "véspera" para "ano que vem").
- **Quem fala, fala.** Diálogo com voz própria (`elenco.py`) e personagem com acessório (`src/videos/pessoas.tsx`): avó de óculos, tio de gorro e bigode, tia com flor, mãe de lenço, prima de rabo de cavalo, garçom de gravata, amiga de laço.
- **Som:** uma música CC0 por vídeo, 10 a 17 efeitos na palavra, silêncio de verdade na virada (`som.py`). Voz ≥ 12 dB acima da trilha (`balanco.py`). Efeito nunca em cima da fala de personagem: "olha o pavê!" sumiu por isso.
- **Voz:** fala curta demais perde sílaba ("tá quase!" virou "quase"); usar 4 palavras ou mais. Palavra que o teste ouve errado ("Cobre") troca-se por sinônimo.
- **Antes de renderizar, nesta ordem:** `provisorio.py` + `cenas.sh` (ver cenas sem voz) → `margem.py` (botões) → `presync.py --aplica` (legenda) → `ensaio.sh` → `pipeline.sh`. Isso evita quase toda repetição de render.
- Legenda quebra em ":" para não entregar a fala junto com o narrador ("MESA: DUAS.").
- Legenda de postagem segue a fila: texto + CAPS AD/SUS + CVV 188 + 5 hashtags. Gerar com `scripts/video/linhas_fila.py`. Ler a fila ANTES de propor horário e conferir se a história nova repete um tema já marcado.

## 22/12/2026 · rodada das 12:37 (pack de 25/12 e 31/12)
- Os packs voltam sempre ao molde "fato, Mas, explicação, conselho, quem é você". Reescrever como cena é o padrão, não a exceção. Conferir cada tema contra os vídeos já aprovados antes de escrever (visita x golinho, open bar x taça).
- Quando a rodada agendada e a conversa tratam o mesmo horário, vale o roteiro que tem ok do Galvão; o outro vira reserva, e a pergunta vai no aviso.
- Fonte da página de recusa do NIAAA: www.rethinkingdrinking.niaaa.nih.gov/tools/worksheets-more/building-your-drink-refusal-skills (sem "www" não abre).
