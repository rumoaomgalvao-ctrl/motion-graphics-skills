#!/usr/bin/env python3
"""Estilo "SPEC v4" (pack 2026-12-18 em diante): tipografia Archivo 800/900 com
tracking +0.02em, headline no topo só nos primeiros segundos, legenda de 1 a 3
palavras com pop 1.12->1.00 e palavra-chave amarela, palavra de impacto sozinha,
grande e dourada, marca d'água fixa, selos, cartões e placar diagramado.

Funções de desenho usadas por render_v4.py (gerados) e render_corte.py (cortes).
Fontes: ARCHIVO_DIR (padrão ~/conquiste-work/fonts) com archivo-latin-800/900-normal.woff2
(npm @fontsource/archivo, licença OFL).
"""
import math, os, re, unicodedata
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
FONT_DIR = os.environ.get("ARCHIVO_DIR", os.path.expanduser("~/conquiste-work/fonts"))
COR = {
    "creme": (255, 249, 236, 255), "branco": (255, 255, 255, 255), "amarelo": (255, 196, 0, 255),
    "dourado": (245, 179, 1, 255), "fundo": (11, 18, 32, 255), "alerta": (255, 77, 77, 255),
    "vilao": (124, 58, 237, 255), "sucesso": (47, 191, 113, 255), "preto": (0, 0, 0, 255),
    "marca": (255, 249, 236, 235),
}
TRACK = 0.035  # em (folga entre letras; o contorno grosso comia o respiro de 0.02)
WORD_GAP = 0.22  # em extra em cada espaço entre palavras


def cor(c):
    if isinstance(c, str):
        return COR[c] if c in COR else tuple(int(c.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)) + (255,)
    return tuple(c) if len(c) == 4 else tuple(c) + (255,)


@lru_cache(None)
def fonte(size, peso=900):
    return ImageFont.truetype(f"{FONT_DIR}/archivo-latin-{peso}-normal.woff2", int(size))


def norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9%]", "", s)


def ease_out_cubic(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def ease_out_back(x, s=2.2):
    x = max(0.0, min(1.0, x)) - 1
    return 1 + (s + 1) * x ** 3 + s * x ** 2


def ease_in_out_cubic(x):
    """acelera devagar e freia devagar (pedido Rafael 12-18: todo elemento se move assim)"""
    x = max(0.0, min(1.0, x))
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


# movimento padrão de TODO elemento: entra deslizando, deriva enquanto está na tela, sai deslizando.
# Tudo com ease-in-out (senoide na deriva também acelera e freia devagar). Nada de back.out/pop.
MOV = {"entra": 0.45, "sai": 0.35, "desloc": 56, "s0": 0.86, "deriva": 7, "periodo": 2.6, "respira": 0.025}
_DIR = {"baixo": (0, 1), "cima": (0, -1), "esq": (-1, 0), "dir": (1, 0)}


def movimento(t, t0, t1, de="baixo", fase=0.0):
    """(alpha, escala, dx, dy) de um elemento visível entre t0 e t1"""
    if t < t0 or t > t1:
        return 0.0, 1.0, 0.0, 0.0
    dur = max(0.05, t1 - t0)
    en, sa = min(MOV["entra"], dur * 0.4), min(MOV["sai"], dur * 0.3)
    ux, uy = _DIR.get(de, (0, 1))
    pe = ease_in_out_cubic((t - t0) / en)
    ps = ease_in_out_cubic((t1 - t) / sa) if t1 - t < sa else 1.0
    a = min(pe, ps)
    s = (MOV["s0"] + (1 - MOV["s0"]) * pe) * (0.92 + 0.08 * ps)
    off = MOV["desloc"] * ((1 - pe) - 0.6 * (1 - ps))
    w = 2 * math.pi * (t - t0) / MOV["periodo"]
    dx = ux * off + MOV["deriva"] * 0.6 * math.sin(w * 0.73 + fase * 1.7)
    dy = uy * off + MOV["deriva"] * math.sin(w + fase)
    s *= 1 + MOV["respira"] * math.sin(w * 0.5 + fase)
    return a, s, dx, dy


def largura(txt, f):
    """largura com tracking TRACK e espaço entre palavras alargado por WORD_GAP"""
    return (sum(f.getlength(ch) for ch in txt) + TRACK * f.size * max(0, len(txt) - 1)
            + WORD_GAP * f.size * txt.count(" "))


def texto(linhas, size, peso=900, fill="branco", stroke=12, stroke_fill="preto", destaque=None,
          cor_destaque="amarelo", lh=None, sombra=(0, 6, 140), align="center"):
    """linhas: lista de str. destaque: conjunto de palavras normalizadas pintadas com cor_destaque.
    Devolve sprite RGBA justo. Tracking +0.02em, line-height >= 1.25."""
    f = fonte(size, peso)
    lh = lh or int(size * 1.25)
    destaque = {norm(d) for d in (destaque or [])}
    asc = f.getbbox("ÂÉÍÁ")[1]  # topo real com acento
    base_top = -asc
    pad = stroke + 6 + (sombra[1] if sombra else 0)
    ws = [largura(l, f) for l in linhas]
    w = int(max(ws) + 2 * pad)
    h = int(lh * (len(linhas) - 1) + (f.getbbox("Ágj")[3] - asc) + 2 * pad)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    # posições de cada caractere (tracking + espaço de palavra largo)
    pos = []
    y = pad + base_top
    for l, wl in zip(linhas, ws):
        x = (w - wl) / 2 if align == "center" else pad
        pals = l.split(" ")
        for i, pal in enumerate(pals):
            c = cor(cor_destaque) if norm(pal) in destaque else cor(fill)
            for ch in pal:
                pos.append((x, y, ch, c))
                x += f.getlength(ch) + TRACK * size
            if i < len(pals) - 1:
                x += f.getlength(" ") + TRACK * size + WORD_GAP * size
        y += lh
    # 1º todos os contornos, depois todos os preenchimentos: o contorno de uma letra nunca
    # cobre o miolo da vizinha (desenhar letra a letra com stroke fundia "COROA", "SEMPRE")
    for camada in (("sombra",) if sombra else ()) + ("texto",):
        lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        ox, oy = (sombra[0], sombra[1]) if camada == "sombra" else (0, 0)
        if stroke:
            sc = (0, 0, 0, 255) if camada == "sombra" else cor(stroke_fill)
            for x, y, ch, c in pos:
                d.text((x + ox, y + oy), ch, font=f, fill=sc, stroke_width=stroke, stroke_fill=sc)
        for x, y, ch, c in pos:
            d.text((x + ox, y + oy), ch, font=f, fill=(0, 0, 0, 255) if camada == "sombra" else c)
        if camada == "sombra":
            a = lay.getchannel("A").point(lambda v: v * sombra[2] // 255)
            lay.putalpha(a)
        im.alpha_composite(lay)
    return im


def chip(txt, size=44, fundo="fundo", fill="creme", pad=(28, 18), raio=20, borda=None, peso=900, icone=None):
    """cartão/selo: texto em caixa arredondada (padding >= 24px na horizontal)."""
    t = texto([txt], size, peso, fill=fill, stroke=0, sombra=None)
    iw = 0
    if icone:
        iw = int(size * 0.9) + 14
    w, h = t.width + 2 * pad[0] + iw, t.height + 2 * pad[1]
    im = Image.new("RGBA", (w + 12, h + 14), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([6, 10, w + 6, h + 10], raio, fill=(0, 0, 0, 120))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([6, 4, w + 6, h + 4], raio, fill=cor(fundo),
                        outline=cor(borda) if borda else None, width=4 if borda else 0)
    if icone:
        s = int(size * 0.9)
        ic = desenha_icone(icone, s, cor(fill))
        im.alpha_composite(ic, (6 + pad[0], 4 + (h - s) // 2))
    im.alpha_composite(t, (6 + pad[0] + iw, 4 + pad[1]))
    return im


def desenha_icone(nome, s, c):
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if nome == "check":
        d.line([(s * .12, s * .55), (s * .4, s * .82), (s * .9, s * .2)], fill=c, width=max(4, s // 7), joint="curve")
    elif nome == "x":
        w = max(4, s // 7)
        d.line([(s * .18, s * .18), (s * .82, s * .82)], fill=c, width=w)
        d.line([(s * .82, s * .18), (s * .18, s * .82)], fill=c, width=w)
    elif nome == "coracao":
        pts = []
        for k in range(120):
            a = 2 * math.pi * k / 120
            x = 16 * math.sin(a) ** 3
            y = 13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)
            pts.append((s / 2 + x * s / 36, s / 2 - y * s / 36 - s * 0.03))
        d.polygon(pts, fill=c)
    return im


def coracao(size, c="alerta"):
    return desenha_icone("coracao", size, cor(c))


def marca(txt="@conquiste.independencia", size=34):
    return texto([txt], size, 800, fill="marca", stroke=6, sombra=None, align="left")


def balao(txt_linhas, size=48, fundo="creme", fill="fundo", cauda="baixo-esq"):
    t = texto(txt_linhas, size, 900, fill=fill, stroke=0, sombra=None)
    pad = (30, 22)
    w, h = t.width + 2 * pad[0], t.height + 2 * pad[1]
    im = Image.new("RGBA", (w + 20, h + 50), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([10, 6, w + 10, h + 6], 26, fill=cor(fundo), outline=(0, 0, 0, 255), width=5)
    cx = 10 + (w * 0.25 if cauda == "baixo-esq" else w * 0.75)
    d.polygon([(cx - 22, h + 2), (cx + 22, h + 2), (cx - 6 if cauda == "baixo-esq" else cx + 6, h + 44)],
              fill=cor(fundo), outline=(0, 0, 0, 255))
    d.line([(cx - 19, h + 4), (cx + 19, h + 4)], fill=cor(fundo), width=6)
    im.alpha_composite(t, (10 + pad[0], 6 + pad[1]))
    return im


# ---------- legenda palavra por palavra ----------
def grupos_legenda(palavras, t0, t1, maxw=3, gap=0.45, impacto=(), size=72, maxpx=900):
    """1 a 3 palavras por chunk; quebra em pontuação, pausa > gap e largura > maxpx;
    palavra de impacto vira chunk sozinho."""
    imp = {norm(x) for x in impacto}
    f = fonte(size)
    ws = [w for w in palavras if t0 - 0.01 <= w["start"] < t1]
    grupos, cur = [], []
    for w in ws:
        txt = re.sub(r"[,.;:…]+$", "", w["text"].upper().strip())
        it = {"txt": txt, "start": w["start"], "end": w["end"], "imp": norm(w["text"]) in imp}
        fecha = cur and (len(cur) >= maxw or w["start"] - cur[-1]["end"] > gap or cur[-1].get("brk")
                         or it["imp"] or cur[-1]["imp"]
                         or largura(" ".join(c["txt"] for c in cur + [it]), f) > maxpx)
        if fecha:
            grupos.append(cur)
            cur = []
        cur.append(it)
        if re.search(r"[.,?!;:…]$", w["text"]):
            it["brk"] = True
    if cur:
        grupos.append(cur)
    out = []
    for i, g in enumerate(grupos):
        a = g[0]["start"]
        b = g[-1]["end"] + 0.3
        if i + 1 < len(grupos):
            b = min(b, grupos[i + 1][0]["start"])
        b = min(b, t1)
        out.append({"t0": a, "t1": b, "words": g, "imp": g[0]["imp"]})
    # SPEC v4 §7: o quadro 0 já tem legenda — a 1ª palavra que começa até 0.5 s é puxada pro 0
    if out and out[0]["t0"] <= t0 + 0.5:
        out[0]["t0"] = t0
    return out


@lru_cache(4096)
def _sprite_chunk(txt, chave, imp, size):
    if imp:
        return texto([txt], int(size * 1.55), 900, fill="dourado", stroke=16, sombra=(0, 7, 150))
    return texto([txt], size, 900, fill="branco", stroke=14, destaque={chave} if chave else None,
                 cor_destaque="amarelo", sombra=(0, 6, 153))


def legenda_sprite(g, t, chaves, size=72, pop=True):
    """sprite do chunk ativo com pop (1.12->1.00 em 160ms; impacto 1.3->1.0).
    pop=False: hard cut (SPEC v7: proibido pop que desloque a leitura)."""
    txt = " ".join(w["txt"] for w in g["words"])
    chave = next((norm(w["txt"]) for w in g["words"] if norm(w["txt"]) in chaves), "")
    im = _sprite_chunk(txt, chave, g["imp"], size)
    if not pop:
        return im
    p = ease_out_cubic((t - g["t0"]) / 0.16)
    s0 = 1.3 if g["imp"] else 1.12
    sc = s0 + (1 - s0) * p
    if abs(sc - 1) > 0.003:
        im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BICUBIC)
    return im


def cola(frame, im, x, y, ancora="centro", alpha=1.0):
    """cola recortando nas bordas. ancora: centro | topo (x centro, y topo) | esq-topo"""
    if im is None:
        return
    if alpha < 1:
        if alpha <= 0.01:
            return
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
    if ancora == "centro":
        x, y = x - im.width / 2, y - im.height / 2
    elif ancora == "topo":
        x = x - im.width / 2
    x, y = int(round(x)), int(round(y))
    l, t = max(0, x), max(0, y)
    r, b = min(frame.width, x + im.width), min(frame.height, y + im.height)
    if r <= l or b <= t:
        return
    frame.alpha_composite(im.crop((l - x, t - y, r - x, b - y)), (l, t))


def envelope(t, t0, t1, entra=0.22, sai=0.2, pop=True):
    """(alpha, escala) de um elemento que entra com pop back.out e sai com fade"""
    if t < t0 or t > t1:
        return 0.0, 1.0
    a = min(1.0, (t - t0) / 0.08)
    if t1 - t < sai:
        a = min(a, max(0.0, (t1 - t) / sai))
    s = 0.6 + 0.4 * ease_out_back((t - t0) / entra) if pop else 1.0
    return a, s


def escala(im, s):
    if abs(s - 1) < 0.003:
        return im
    return im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.BICUBIC)
