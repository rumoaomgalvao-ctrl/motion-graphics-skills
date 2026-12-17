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
- **Upload pelo conector do Drive:** limite de cerca de 7 MB por arquivo e 10 MB por chamada. Os finais a CRF 18 têm de 9 a 11 MB e **não sobem**. Capas, contact sheets e relatórios sobem normalmente. Decisão sobre os MP4: pendente com Rafael (ver entrada de 2026-12-17).
- **Transcrição:** ElevenLabs Scribe (`stt.sh`) dá tempo por palavra confiável em pt-BR. Corrija a grafia via `correcoes` (ex.: "Calção" para "Caução", "Cê" para "Você").
- **Loudness:** loudnorm em duas passadas para -14 LUFS e TP -1.5 deu de -12.9 a -14.2 LUFS e TP ≤ -1.4 em todos.

## 2026-12-17: primeiro pack (teste manual)

- 14/14 cenas válidas (720x1280, 24fps, 8.04s, com áudio). Saída 7 finais de 13.0 a 14.2s, QA técnico 7/7 OK.
- Primeiro render: pills de valor encostando no rosto (01), X do 04 sobrando após o corte, chave do 02 sobre o braço, placares pequenos (34px, subir para 40+), espaço curto entre palavras da legenda. Tudo corrigido no segundo render.
- O QA visual por contact sheet (2 fps, 10x3) pegou todos os problemas. Não pule essa etapa.
- Divergências de fala vs roteiro: 05 cena 2 sem "no link". 06 "Continua" seco. Registradas para Rafael.
- Pendências: arquivos de trilha/SFX, valor do cartão na testa do tênis (06), forma de subir os MP4 maiores que 7 MB.
