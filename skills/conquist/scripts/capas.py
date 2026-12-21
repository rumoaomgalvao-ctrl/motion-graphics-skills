#!/usr/bin/env python3
"""Etapa 3 — capas 1080x1920: frame limpo da base (sem overlay) + título curto
do hook num cartão de alto contraste na faixa segura central-baixa.

Uso: capas.py <workdir> <spec.json>   (usa reel["capa"] = {"t": seg, "titulo": str,
"destaque": [palavras], "y": centro opcional})
"""
import json, os, subprocess, sys
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
from overlay import draw_lines, boxed  # noqa: E402

workdir, spec = sys.argv[1], json.load(open(sys.argv[2]))
os.makedirs(f"{workdir}/capas", exist_ok=True)
for r in spec["reels"]:
    c = r.get("capa")
    if not c:
        continue
    fr = f"{workdir}/capas/.{r['id']}.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(c["t"]), "-i", f"{workdir}/base/{r['id']}.mp4",
                    "-frames:v", "1", fr], check=True)
    im = Image.open(fr).convert("RGBA")
    txt = draw_lines(c["titulo"], c.get("tam", 96), "branco", 14, hl=c.get("destaque"), maxw=900)
    card = boxed(txt, (0, 0, 0, 150), pad=(30, 24), radius=30, shadow=False)
    y = c.get("y", 1280)
    im.alpha_composite(card, ((1080 - card.width) // 2, int(y - card.height / 2)))
    out = f"{workdir}/capas/{r['id']}_capa.png"
    im.convert("RGB").save(out)
    os.remove(fr)
    print(out)
