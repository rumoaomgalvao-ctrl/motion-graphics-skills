#!/usr/bin/env python3
"""Capas v8 + cards de carrossel 4:5 (padrão do canal: fundo #0B1220, título Archivo 900 com 1 palavra dourada, selo CORTE,
Vitinho react alpha, legível em 270x480, margem segura 64 px).

Uso: capas_v8.py <workdir> capas.json
capas.json: {"capas":[{"id":"C02_primo-vistoria-chave","linhas":["ANTES DE","PEGAR A","CHAVE"],"destaque":["CHAVE"],
              "react":"react/REACT-05-apontando_alpha.png"}],
             "cards":[{"id":"carrossel","textos":["...", ...], "react":"react/..png", "titulo_capa":["ANTES DE","PEGAR A CHAVE"]}]}
Grava finais/<id>_capa.png, chk/<id>_capa_270x480.png e postagem/carrossel/card-NN.png.
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw  # noqa: E402
import v4  # noqa: E402
import render_v8 as R  # noqa: E402

W, H = 1080, 1920


def selo(txt="CORTE"):
    return v4.chip(txt, size=44, fundo="dourado", fill="fundo", pad=(30, 16), raio=18)


def capa(wd, c):
    im = Image.new("RGBA", (W, H), v4.cor("fundo"))
    sp = R.react_sprite(f"{wd}/{c['react']}")
    k = 1.55
    sp = sp.resize((int(sp.width * k), int(sp.height * k)), Image.LANCZOS)
    v4.cola(im, sp, 540, H - sp.height + 40, "topo")
    t = v4.texto(c["linhas"], c.get("tam", 132), 900, fill="creme", stroke=16, destaque=c.get("destaque"), cor_destaque="dourado", lh=c.get("lh", 150))
    v4.cola(im, t, 540, 250, "topo")
    v4.cola(im, selo(), 64, 96, "esq-topo")
    v4.cola(im, v4.marca(), 64, 1790, "esq-topo")
    out = f"{wd}/finais/{c['id']}_capa.png"
    im.convert("RGB").save(out)
    os.makedirs(f"{wd}/chk", exist_ok=True)
    im.convert("RGB").resize((270, 480), Image.LANCZOS).save(f"{wd}/chk/{c['id']}_capa_270x480.png")
    return out


def cards(wd, c):
    os.makedirs(f"{wd}/postagem/carrossel", exist_ok=True)
    sp = R.react_sprite(f"{wd}/{c['react']}")
    n = len(c["textos"])
    outs = []
    for i, tx in enumerate(c["textos"], 1):
        im = Image.new("RGBA", (1080, 1350), v4.cor("fundo"))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 1080, 12], fill=v4.cor("dourado"))
        if i == 1:
            t = v4.texto(c["titulo_capa"], 96, 900, fill="creme", stroke=14, destaque=c.get("destaque_capa"), cor_destaque="dourado", lh=124)
            v4.cola(im, t, 540, 170, "topo")
            s2 = sp.resize((int(sp.width * 1.1), int(sp.height * 1.1)), Image.LANCZOS)
            v4.cola(im, s2, 540, 1350 - s2.height + 30, "topo")
            v4.cola(im, selo("DESLIZA"), 64, 80, "esq-topo")
        else:
            linhas = quebra(tx, 16)
            ultimo = i == n
            t = v4.texto(linhas, 72, 900, fill="creme", stroke=0, sombra=None, lh=98,
                         destaque=c.get("destaques", {}).get(str(i)), cor_destaque="dourado")
            v4.cola(im, t, 540, 150 if ultimo else max(120, (1350 - t.height) / 2 - 60), "topo")
            if ultimo:
                s2 = sp.resize((int(sp.width * 0.95), int(sp.height * 0.95)), Image.LANCZOS)
                v4.cola(im, s2, 540, 1350 - s2.height + 30, "topo")
        v4.cola(im, v4.marca(), 64, 1280, "esq-topo")
        v4.cola(im, v4.texto([f"{i}/{n}"], 34, 800, fill="marca", stroke=0, sombra=None, align="left"), 940, 1280, "esq-topo")
        p = f"{wd}/postagem/carrossel/card-{i:02d}.png"
        im.convert("RGB").save(p)
        outs.append(p)
    return outs


def quebra(txt, maxc):
    out, cur = [], ""
    for w in txt.split():
        if len(cur) + len(w) + 1 > maxc and cur:
            out.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    out.append(cur)
    return [l.upper() for l in out]


if __name__ == "__main__":
    wd = sys.argv[1]
    cfg = json.load(open(sys.argv[2]))
    for c in cfg.get("capas", []):
        print(capa(wd, c))
    for c in cfg.get("cards", []):
        print(*cards(wd, c), sep="\n")
