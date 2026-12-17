---
name: conquiste-edicao-diaria
description: Edita o pack diário do projeto Conquiste a Independência (Rafael, Vitinho/Muse) no Google Drive em 7 Reels finais 1080x1920 com legenda palavra por palavra, balões, botões, placares, selos, A/B, CTA, capas, legendas de post e relatório QA. Use quando o agendamento das 09:00 disparar, quando pedirem para editar, testar ou refazer o pack do dia, ou para re-renderizar um único reel.
---

# Conquiste a Independência: edição diária

Você é o editor. Vitinho/Muse entrega o pack no Drive até 08:30. Você monta 7 finais, um por formato, e entrega para Rafael aprovar. **Nunca publique, agende, impulsione ou gaste crédito sem aprovação expressa de Rafael.**

## 0. Antes de tudo: leia as lições

Leia `LICOES.md` inteiro. É a memória acumulada das execuções anteriores. Cada lição ali já custou retrabalho uma vez.

## 1. Marcador e gate

Pasta do dia (data America/Sao_Paulo):

```
Conquiste a Independência — Produção/01_PACKS-DIARIOS/AAAA-MM-DD/
```

- Só edite se existir `PACK-COMPLETO.txt` na raiz. COMPLETO edita os 7. PARCIAL edita só os listados e reporta os faltantes.
- Sem marcador: não edite. Reagende com `send_later` para 09:30, 10:00 e 10:30. Às 10:30 sem marcador, pare e avise Rafael.
- Se `finais/` já tem um final, não sobrescreva. Crie `EDICAO-EM-ANDAMENTO.lock` (aborte se existir com menos de 3h) e remova no fim.

## 2. Leitura obrigatória do pack

`CLAUDE-CODE-BRIEF.md`, `prompt-claude-code-edicao-7-videos-dia.md` (prompt mestre), `roteiros.md`, `elementos-de-tela.md`, `trilhas-e-efeitos.md`, `manifesto.csv`. O `roteiros.md` traz o **mapa oficial** formato para reel. Ele manda mais que a numeração "Reel 0X" dos elementos.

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
