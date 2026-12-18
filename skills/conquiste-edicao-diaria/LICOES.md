# Lições acumuladas

Leia antes de editar. Acrescente uma entrada datada ao final de cada execução.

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
