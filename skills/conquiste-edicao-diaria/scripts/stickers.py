#!/usr/bin/env python3
"""Recorta stickers das folhas de elementos do Drive (ELE/PER/CAR/SIS, 768x1376) e gera PNG com
alpha, contorno branco e sombra, prontos para o elemento `sticker` do render_v4.

Uso: stickers.py <dir_folhas> <dir_saida> <catalogo.json>
catalogo.json: {"nome": {"folha": "ELE-02", "box": [x0, y0, x1, y1], "tol": 28}, ...}
O fundo é tirado por preenchimento a partir das bordas da caixa (cor do fundo da própria célula,
tolerância `tol`); fica só o maior bloco ligado ao centro + os que encostam nele.
"""
import json, os, sys
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage


def recorta(img, box, tol=28, keep="maior"):
    a = np.asarray(img.crop(box).convert("RGB")).astype(int)
    h, w, _ = a.shape
    borda = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    ref = np.median(borda, axis=0)
    dist = np.sqrt(((a - ref) ** 2).sum(-1))
    fundo_cand = dist < tol
    lab, n = ndimage.label(fundo_cand)
    toca = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    fundo = np.isin(lab, list(toca))
    obj = ~fundo
    obj = ndimage.binary_opening(obj, iterations=1)
    obj = ndimage.binary_fill_holes(obj)
    lab, n = ndimage.label(obj)
    if n == 0:
        raise ValueError(f"nada recortado em {box}")
    tam = ndimage.sum(obj, lab, range(1, n + 1))
    if keep == "maior":
        obj = lab == (int(np.argmax(tam)) + 1)
    else:  # todos os blocos com >= 4% do maior (ex.: moedas soltas)
        obj = np.isin(lab, [i + 1 for i, s in enumerate(tam) if s >= 0.04 * tam.max()])
    alpha = Image.fromarray((obj * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(0.8))
    rgba = img.crop(box).convert("RGBA")
    rgba.putalpha(alpha)
    return rgba.crop(rgba.getbbox())


def estiliza(im, alvo=420, contorno=9, sombra=(0, 10, 110)):
    s = alvo / max(im.size)
    im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
    pad = contorno + 24
    W, H = im.width + 2 * pad, im.height + 2 * pad
    a = Image.new("L", (W, H), 0)
    a.paste(im.getchannel("A"), (pad, pad))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if sombra:
        sh = a.filter(ImageFilter.MaxFilter(contorno * 2 + 1)).filter(ImageFilter.GaussianBlur(8))
        sh = sh.point(lambda v: v * sombra[2] // 255)
        out.paste(Image.new("RGBA", (W, H), (0, 0, 0, 255)), (sombra[0], sombra[1]), sh)
    borda = a.filter(ImageFilter.MaxFilter(contorno * 2 + 1)).filter(ImageFilter.GaussianBlur(1.2))
    out.paste(Image.new("RGBA", (W, H), (255, 249, 236, 255)), (0, 0), borda)
    out.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, 0)))
    out.paste(im, (pad, pad), im)
    return out


if __name__ == "__main__":
    src, dst, cat = sys.argv[1], sys.argv[2], json.load(open(sys.argv[3]))
    os.makedirs(dst, exist_ok=True)
    cache = {}
    for nome, c in cat.items():
        if c["folha"] not in cache:
            cache[c["folha"]] = Image.open(f"{src}/{c['folha']}.jpg").convert("RGB")
        im = recorta(cache[c["folha"]], tuple(c["box"]), c.get("tol", 28), c.get("keep", "maior"))
        estiliza(im, c.get("alvo", 420)).save(f"{dst}/{nome}.png")
        print(nome, im.size)
