# Lições acumuladas

Leia antes de editar. Acrescente uma entrada datada ao final de cada execução.

## 2026-12-21 (tarde): pack 22, react em tela cheia e skill renomeada para /conquist

- **O split foi reprovado** ("muito ruim... como as coisas estão espalhadas, nem da proporção"). Pedido: vídeo em tela cheia, Vitinho sem fundo por cima, reagindo. A versão nova foi aprovada na prova ("agora ficou bom demais"). Padrão na seção 2b.
- **Menos coisa na tela ao mesmo tempo.** Headline fixa + legenda + react + crédito no peito do personagem brigavam. Agora a headline aparece no gancho e na virada e some.
- **Montserrat Black no lugar de Archivo com traço grosso.**
- **Dissolve em emenda de pausa deixa rosto dobrado** quando a pessoa se mexeu (visto na folha de contato, 8 s do corte 2030). `emendas` + `morfa` resolveram.
- **Crop travado do pack vazava 8 px do logo do YouTube** no corte do Primo (borda do logo em x≈810 na fonte). Em tela cheia o crop vai de 398 a 804.
- **Poses avulsas `_alpha` têm braço cortado.** A folha chroma inteira traz as cinco poses completas (só o cotovelo do "chocado" encosta na borda).
- Blocos de Whisper logo depois de pausa podem errar até 0,5 s: decida pela energia do áudio, não pelo STT.
- Fala final mudou para react mudo (adendo do pack): fecho de 1,2 a 1,5 s com ambiência, sem voz.
- Bloqueados por falta de insumo: Nath 09:00 (`FALA-0900` + dublagem) e herói 18:30 (cenas HAMBURGUER-01 a 05).

## Regras permanentes (destiladas das execuções)

- **Mapa oficial do dia em `roteiros.md`.** Em 2026-12-17, `05-microdrama-familiar` usava os elementos do "Reel 07" e as seções "Reel 05/06" eram reservas. Os blocos "06 Novelinha" e "07 Desmontando" no fim de `elementos-de-tela.md` são os que valem para 06 e 07.
- **Cenas do Omni têm 1 a 5s de silêncio antes da fala.** Corte o in-point perto da fala, mas preserve ação visual que conta a história (dinheiro no envelope, chave na porta, papéis na mesa).
- **Ancore elementos na palavra falada (`w:`), nunca nos segundos absolutos do brief.** O brief assume 16s, e o corte real fica com 13 a 14s.
- **Rosto ocupa o topo em quase todo frame.** Hook na faixa segura inferior (y 1060 a 1340), e registre como desvio. Rótulos laterais vão para a lateral que estiver livre no `layout_sheet`.
- **Legenda começa depois do hook.** O hook já diz a frase falada nos primeiros segundos.
- **Elemento com `t1: "fim"` não faz fade.** O CTA fica firme no último frame (bug corrigido em 2026-12-17).
- **Acentos em caixa alta precisam de folga no topo do sprite** (corrigido em `draw_lines`).
- **Geração do Omni pode criar moldura/borda nos últimos frames** (06 cena 2 a partir de 6.70s). Ao usar `hold`, confira o frame congelado.
- **Trilha/SFX:** o pack de 2026-12-17 trouxe só links de busca, sem arquivo nem licença por item. Sem arquivo licenciado no pack, saia só com a voz e reporte. Não baixe nem sintetize por conta própria.
- **Upload pelo conector do Drive:** limite de cerca de 7 MB por arquivo e 10 MB por chamada. Os finais a CRF 18 têm de 9 a 11 MB e não sobem. Padrão: `drive_copy.sh` gera cópias 2-pass com cerca de 6,8 MB, a 3,7 a 4,0 Mbps, sem perda visível no QA. Suba uma por chamada.
- **A calculadora é a "calculadora gratuita de prontidão pra sair de casa"** (errata de 2026-12-17). Nunca use "CORTA 60%", "corte de 60%" nem contador de 0 a 60% em overlay, placar, botão, capa ou legenda de post. Medidor "PRONTIDÃO" sobe sem %. O CTA padrão é calculadora de prontidão + comunidade, nunca "comente TESTE". A errata prevalece sobre as cópias antigas de roteiro e elementos no Drive. `qa.py` bloqueia esses termos.
- **Fala errada só se corrige com crédito** (regenerar a cena ou trocar o áudio na ElevenLabs). Marque `pendente` no spec, reporte e peça aprovação a Rafael. Nunca gaste sem ela.
- **Entrega inclui pacote de pós** (`pospack.py`), com SRT por reel, transcrição, áudio master, timeline de palavras, spec, QA e snapshot do pipeline, mais o LEIA-ME. Rafael pediu isso em 2026-12-17.
- **Transcrição:** ElevenLabs Scribe (`stt.sh`) dá tempo por palavra confiável em pt-BR. Corrija a grafia via `correcoes` (ex.: "Calção" para "Caução", "Cê" para "Você").
- **Loudness:** loudnorm em duas passadas para -14 LUFS e TP -1.5 deu de -12.9 a -14.2 LUFS e TP ≤ -1.4 em todos.

## 2026-12-18: pack 2 (SPEC v4: 01 Choque, herói 05, corte C01 Primo)

- **SPEC v4 é outro estilo**: Archivo, headline só de 0 a 3 s, legenda de 1 a 3 palavras com impacto sozinho em dourado, marca fixa e capa com Vitinho recortado. Por isso nasceram `v4.py`, `render_v4.py`, `render_corte.py` e `capas_v4.py`. `overlay.py` (Inter) fica para o formato antigo.
- **Nível por cena**: a cena P2-01-02 veio a -26,5 LUFS. `base.py` ganhou `nivelar_cenas` (ebur128 por trecho, ganho limitado). A diferença entre falas ficou em 1,4 dB e 0,7 dB.
- **True peak sobe no AAC**: o loudnorm entregou -1,5 e o AAC subiu para -0,4/-0,6 dBTP. `render_v4.py` agora tem `alimiter` no fim (-2,0/-1,6 dBTP, -14,1 LUFS).
- **Quadro 0 sem legenda**: a 1ª palavra em 0,24 s deixava o quadro 0 vazio. `grupos_legenda` puxa para 0 o 1º chunk que começa até 0,5 s.
- **EMO-01..04 eram cópias das cenas P2-01** (md5 igual). Antes de usar insumo de emoção, compare o md5 com as cenas. A fala final do C01 saiu só em legenda (nunca remendar fala de outro tema), pendente de voz com aprovação de crédito.
- **Fala sem voz precisa de tempo de leitura**: 37 palavras com chunks de pelo menos 0,72 s levam 12,2 s (a spec previa 7,4 s). `chunks_fala_sem_voz` quebra só em fim de frase e garante o mínimo.
- **Bruto com transição no fim**: o Primo tem um wipe roxo a partir de 49,15 s, que virou o quadro congelado da pausa. Use `cortes_extra` para cortar antes da transição e confira o último quadro de cada trecho.
- **Tarja queimada na fonte**: `faixa_proibida` limita o crop (y ≤ 585 até 20 s). O face-track Haar com mediana de 0,3 s e gaussiana dá enquadramento estável.
- **Cotas**: o ElevenLabs Scribe ficou com 9 créditos. O faster-whisper small int8 local resolveu; passe o áudio como array numpy, porque o `decode_audio` quebra com o av novo.
- **Drive**: download acima de 10 MB falha. Peça versão leve ao Rafael, que mandou 8 MB. No upload, use a referência `sha256:<hash>:<caminho>` no `base64Content`, uma chamada por arquivo, abaixo de 7 MB.
- **`layout_sheet.sh` só faz 16 quadros**: para 40-60 s, gere quadros-chave por tempo (como em `chk/`).
- **Desvios do pack**: rosto da mãe inconsistente entre as cenas do 05, cédulas com cara de dólar no P2-05-07 e nenhuma trilha licenciada.

## 2026-12-17: primeiro pack (teste manual)

- 14/14 cenas válidas (720x1280, 24fps, 8.04s, com áudio). Saída 7 finais de 13.0 a 14.2s, QA técnico 7/7 OK.
- Primeiro render: pills de valor encostando no rosto (01), X do 04 sobrando após o corte, chave do 02 sobre o braço, placares pequenos (34px, subir para 40+), espaço curto entre palavras da legenda. Tudo corrigido no segundo render.
- O QA visual por contact sheet (2 fps, 10x3) pegou todos os problemas. Não pule essa etapa.
- Divergências de fala vs roteiro: 05 cena 2 sem "no link". 06 "Continua" seco. Registradas para Rafael.
- Pendências: arquivos de trilha/SFX, valor do cartão na testa do tênis (06), forma de subir os MP4 maiores que 7 MB.

## 2026-12-17 (tarde): errata e entrega no Drive

- A errata chegou depois do render. Rafael decidiu: "os de hoje pode deixar passar". Os finais de 2026-12-17 saíram pré-errata: o 01 tem contador em % na tela, e o 04 tem contador e a fala "Corta sessenta por cento". O spec pós-errata ficou no pacote para re-render.
- MP4 no Drive resolvido com `drive_copy.sh`: 7/7 subiram com cerca de 6,8 MB.
- Criados `drive_copy.sh`, `pospack.py` e a varredura de termos proibidos em `qa.py`. Testada contra o spec pré-errata, ela pegou o 01 (contador %) e o 04 (contador + fala), além da legenda de post.
- SRT: quebra por frase (. ? ! ,) e divisão equilibrada até 32 caracteres. Sem isso, sobravam palavras órfãs ("meses?", "vez.").

## 2026-12-18 — pack 2, rodada v7 (regerar 01/05/C01 com mapa de cenas aprovadas)
- Usar SÓ o mapa de cenas aprovadas da spec; conferir bytes de cada asset contra o PACK-COMPLETO antes de montar. Saídas versionadas `_v2` sem tocar a v1 (`capas_v4.py` aceita `sufixo`, `drive_copy.sh` aceita `*_final_vN.mp4`).
- faster-whisper costuma marcar a 1ª palavra em 0.0 s: medir o início real da fala com silencedetect e corrigir à mão palavras erradas no JSON de STT (ex.: "e o que" → "Eu").
- Asset com silêncio digital no meio (05_04 piloto 5.53–6.49 s): duas entradas da mesma cena em `cenas` (corte seco interno) em vez de esticar.
- Cena só de música (05_03, picos altos e corpo -38 LUFS): ganho puro não nivela, porque o limitador final come. Usar `af` por cena em `base.py` (compressor + limitador) mais `ganho_max` por cena; checar o LUFS por cena no final (regra: ≤ 3 dB entre cenas vizinhas).
- `legenda` com `pop: false` (v7 proíbe pop que desloque a leitura).
- Barra/rótulo nunca a menos de ~60 px da legenda (y1330): COFRINHO DA CHAVE subiu para y1190.
- Capa v7: "Vitinho grande (frame da cena aprovada)" → `cena: {video, t, dy}` em `capas_v4.py` (quadro limpo, degradê no topo), sem PNG react.
- Corte do Primo Pobre: o logo play do YouTube e a placa prateada ficam colados no boné. Com o gate v5/v7 (proibido logo/tarja, proibido blur/tarja/emoji) não há recorte possível → STOP e reportar, sem renderizar. Antes de montar um corte, verificar o gate do logo no bruto.
- `render_corte.py` ainda tem react com idle/bob/pop e legenda sem voz; a v5/v7 proíbem os dois. Antes do próximo corte, criar modo v5: react travado (≤ 4 trocas em viradas semânticas, crossfade 80–120 ms), legenda só de fala real, asset da fala do Vitinho com chromakey e silêncio contínuo ≤ 0.60 s.

## 2026-12-18 (agenda 09:00 BRT): bloqueio por lock da sessão interativa
- A execução agendada (12:07 UTC) achou `EDICAO-EM-ANDAMENTO.lock` criado às 11:24 UTC (08:25 BRT) pela sessão interativa, com 0,7 h de idade. Regra do lock vivo: abortar, sem editar nem tocar em `finais/`. Nenhum render, upload de final ou publicação foi feito.
- A sessão interativa já tinha entregue a rodada v7 às 11:49-11:50 UTC (01 e 05 `_final_v2`, `qa-v7.json`, `relatorio-qa-v7.md`, zip de pós, tar da skill `_v7`) e não removeu o lock. Lock órfão não vence antes de 3 h; as retentativas das 09:30/10:00/10:30 também cairiam nele.
- Novo `scripts/gate.py` (idade do lock, finais mais novos que o lock) e regra na seção 1 do SKILL.md. A sessão interativa deve apagar o lock ao terminar.
- Estado herdado: 01 (42,9 s) e 05 (53,3 s) APROVADO_QA aguardando Rafael; C01 BLOCKED_ASSET_MISSING (logo do YouTube no boné do Primo), decisão de Rafael: outro bruto ou exceção ao gate.
- O escopo de hoje é só 3 finais (01, 05, C01), não os 7 do prompt padrão; 02/03/04/06/07 estão fora do escopo no `PACK-COMPLETO.txt`. Ler o campo ESCOPO antes de reportar "7 finais".

## 2026-12-19 (agenda 09:00 BRT): pack 3, SPEC v8, cortes C02 Primo, C03 Bruno, C04 Me Poupe
- Pack COMPLETO, sem lock, 3 cortes com fala final com voz presente (bytes conferidos contra o PACK-COMPLETO). Nada publicado.
- **ffmpeg arredonda o `crop` de largura ímpar em yuv420p** (1047 do C03): o quadro saiu cisalhado (diagonais). Corrigido em `render_v8.py` com `format=rgb24` antes do `crop`. O contact sheet pegou na hora.
- **Whisper:** medium dá o texto melhor, small dá os tempos certos (onsets conferidos contra vales de energia; o medium atrasou 0,05-0,15 s e estourava a tolerância de 120 ms). `refina_tempos` junta os dois. Abertura do C03 ininteligível nos dois modelos: sem legenda, avisado.
- **Legenda sobre pausa:** o tempo por palavra do Whisper estica a palavra sobre o silêncio. `refina_chunks` usa a máscara de voz do áudio final para quebrar chunk que atravessa silêncio > 0,18 s. Sem isso o QA acusou "GELADEIRA CHEIA OU" parada 0,30 s sobre pausa.
- **Fala do Flow tem pausas de 0,8-1,0 s e entrada de 0,2-0,4 s:** `monta_voz` apara a entrada, comprime pausas internas > 0,50 s e deixa cauda de 0,35 s (corte seco de vídeo e áudio juntos, sem salto visível).
- **Chroma:** o fundo "#00FF00" vem como verde ~(33,129,67). Key por `g - max(r,b)` + despill funcionou (0 pixel verde residual no QA).
- **Insert de meme do C04 era cena de filme de terceiro, com áudio forte:** a spec manda áudio contínuo; mantido e sinalizado ao Rafael (decisão pendente).
- **Spec com conta que não fecha:** C03 (cru só 0-27,0 s) dá no máximo ~35 s contra o mínimo de 36 s. Entregue 34,63 s como REPROVADO_QA por duração, com as opções. Antes de montar, some cru + freeze + fala para ver se cabe.
- **Voz C04 sem o artigo "o"** (os dois modelos concordam): legenda segue o roteiro e a diferença vai ao Rafael.
- Drive: conector só lê/escreve em pastas criadas por ele; `finais/` e `postagem/` aceitam novos arquivos, os insumos do pack não são editáveis (nem precisa).
- Container novo a cada dia: reinstalar faster-whisper/opencv/fonte (cerca de 3 min). Masters CRF 18 (10-18 MB) não sobem; só as cópias 2-pass de 6,5 MiB.

## 2026-12-19: C04 v2 (excisão do insert de meme)

- **Insert de terceiro com áudio de terceiro: prefira a excisão ao freeze.** Rafael pediu a v2 do C04 sem o freeze de 3 s, que deixava tocando por baixo o som de uma cena de filme. A spec nova é `excisao: [{de, ate, xf}]` no corte_v8: o trecho sai de vez e o segmento seguinte entra com um crossfade de áudio de `xf` s. O áudio do segmento anterior é prolongado em `xf`, então a duração e o sincronismo não mudam. Reacts, legendas e fala final andam sozinhos, porque são ancorados em palavras.
- **Corte nos vales medidos, não nos números redondos do brief.** Meça a energia em janelas de 20 ms em volta da emenda e corte nos vales abaixo de −40 dB entre o fim da frase e o início da próxima. No C04 isso deu 22,46→25,49 em vez de 22,40→25,40, porque o som do filme seguia até 25,46. Os dois pontos também precisam cair fora do vídeo do insert.
- **STT adianta onsets (0,05–0,15 s).** Uma palavra logo depois da emenda ("Outro") ganhava início dentro da excisão e sumia da legenda. Agora `remapeia` prende o início no começo do segmento quando o fim da palavra cai depois da emenda.
- **Contact sheet:** `fps=1/2` amostra o meio do intervalo (1, 3, 5 s…). Para os rótulos baterem com o tempo, use `select='not(mod(n,60))'`.
- O STT medium não vem em cache no container. O download pelo HF funcionou (~1,5 GB), e o texto bateu com a v1.

## 2026-12-20 (agenda 09:00 BRT): pack 4, sem pasta do dia às 09:04 BRT
- Disparo às 12:03 UTC (09:03 BRT). `01_PACKS-DIARIOS/` só tinha 2026-12-17, 18 e 19: a pasta 2026-12-20 e o `PACK-COMPLETO.txt` não existiam (busca por título e por ancestral da pasta, sem resultado). Sem insumo, nada foi baixado, renderizado, publicado ou agendado para publicação.
- Havia pastas de 2026-12-20 de OUTRO projeto no Drive (títulos "E se você...", fora de `Conquiste a Independência — Produção`) e tars `skills-`/`video-studio-src-` de hoje. Não são insumo deste pack: a busca por título `2026-12-20` devolve ruído, filtre por `ancestors` da pasta `01_PACKS-DIARIOS`.
- Tar mais recente em `_pipeline/` é `..._2026-12-19_c04v2` (sufixos `_vN`/`_cNNvN` não ordenam por nome: ordene por `createdTime`).
- `gate.py` ganhou `--pasta-existe` e `--marcador-existe` (saída 5: AGUARDAR/PARAR conforme o horário BRT, 10:30 é o limite).
- Retentativas: `send_later` não existe neste ambiente; usado CronCreate (sessão apenas, em horário local do container = UTC, ou seja 12:30/13:00/13:30 UTC). Se a sessão acabar, as retentativas morrem: o 10:30 BRT sem marcador fica sem aviso automático, então avise Rafael já na primeira execução quando não houver pasta.

## 2026-12-21 (agenda 09:00 BRT): pack 5, herói único "Sheik do Pix Recusado", já entregue por sessão interativa
- Disparo às 12:03 UTC (09:03 BRT). Pack COMPLETO (marcador às 22:57 UTC de 20/12), sem lock. Escopo = 1 final (5 cenas Flow, `SPEC-TECNICA-CLAUDE-CODE-SHEIK-21.md`), não os 7 padrão. O `RODAR-PACK-*.txt` na raiz do pack é o comando do Rafael para esta execução.
- `finais/` já tinha `SHEIK_final_v1` (23:25 UTC) e `SHEIK_final_v2.mp4` (06:55 UTC, 7,08 MB, 30,0 s, dissolve 0,2 s, legendas ancoradas na fala, reenquadre por rosto) com `qa-sheik(-v2).json`, relatórios, contact sheets e `postagem/SHEIK_legenda-post_v1.txt`. A v2 veio de feedback do Rafael ("transição ruim, legendas fora"). Regra aplicada: finais existentes, nada de re-render nem sobrescrita; a agenda só confere, resume e avisa.
- Novo `gate.py --finais-existentes N` (saída 6, JA_ENTREGUE): finais já presentes e sem lock. Complementa o caso do lock órfão.
- Aprendizados registrados pela sessão interativa (valem para os próximos heróis de cena única): (1) legenda da spec é frase-resumo; ancore a legenda nas palavras faladas (blocos de 1 a 3 palavras, entrada 40 ms antes da palavra); (2) rosto em tamanho diferente por cena faz o corte seco "pular": reenquadre por detecção de rosto (zoom 1,04-1,26) e use dissolve de 0,2 s quando o Rafael reclamar da transição; (3) valor gigante da cena que sai some 0,15 s antes do dissolve; (4) anti-mudo reduz 5 cenas de 8 s para ~30 s; a spec pedia ~40 s, o que é decisão do Rafael; (5) palavrão aparece mascarado na tela, a fala fica.
- Pendências herdadas, não minhas de resolver: ouvir "gin" (cena 1) e "a melhor roupa" (cena 3); duração 30 s vs ~40 s; dissolve vs corte seco da spec; item `sheik-pix-recusado-v2` da fila da publicadora segue com o Rafael (post previsto 12:30 BRT).
- Retentativas: não aplicáveis (marcador existia). Nada baixado/renderizado nesta execução; QA visual não rodado porque nenhum quadro novo foi produzido.

## 2026-12-18 (noite): elementos das folhas (lições que só estavam no repositório)
- **Texto: traço de um caractere não pode cobrir o preenchimento do anterior.** Desenhar letra a letra com stroke fazia as letras se sobreporem (Rafael, 12-18). `v4.texto` desenha TODOS os contornos numa passada e TODOS os preenchimentos depois. Tracking 0.035em e WORD_GAP 0.22em por espaço. Confira em resolução cheia, não só no contact sheet.
- **Use as folhas da marca no Drive** (03_elementos, 04_cartoes, 01_personagens etc.). Cada coisa que o personagem fala ganha seu "momento de brilhar" com um objeto recortado da folha (`stickers.py` + `sticker` no spec). Posicione fora de rosto, legenda (y≈1330), faixa inferior e coluna de ações. Valide com preview por sticker antes do render. Rostos: só PER-01..06; ELE-05/09/12 e CAR-05 só para objetos.
- **Todo elemento se move, e com ease-in-out** (Rafael, 12-18): acelera devagar e freia devagar. Nada de pop back.out. `v4.movimento` faz o elemento entrar deslizando com escala 0.86→1, derivar em senoide e sair deslizando, e vale para chip, texto, balão, placar, barra, headline e sticker.
- **Viradas de cena ganham transição** (`transicoes`): borrão horizontal de 4 quadros + flash creme leve, sem mexer em tempo ou áudio.

## 2026-12-21 (noite): corte 09:00 Nath em tela cheia
- **Falta de FALA final não trava o corte.** Com o bruto no Drive, monte o react sem fala e avise o desvio.
- **Plano de corte na fonte** (entrevistador, 8,0 a 9,1 s): o rosto saía do quadro com o crop fixo. `crops` por trecho resolve; ache os limites com `select='gt(scene,0.2)'` a 30 fps.
- **Confira os últimos 20 quadros antes de fixar `b`.** A fonte trocava de plano em 34,60 s e ela piscava antes; o congelado do fecho sairia de olho fechado.
- **Tropeço de fala** ("pela ótica da... do devedor"): pausa com respiro máximo de 0,18 s tirou o "da" sem buraco.
- O render agora monta quadros em paralelo (35 s de vídeo em cerca de 2 min com 4 núcleos).
- **Entrega:** vídeos no Drive. A regra do GitHub continua valendo: só repositório privado, só a pedido do Rafael. Os repositórios da sessão eram públicos: conferir `visibility` antes de subir.
