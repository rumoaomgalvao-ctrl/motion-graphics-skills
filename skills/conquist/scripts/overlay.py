#!/usr/bin/env python3
"""Etapa 2 — desenha os elementos de tela (hook, legenda palavra por palavra,
cartões, balões, selos, placares, barras, contadores, A/B, CTA, setas) quadro a
quadro com Pillow e compõe sobre a base com ffmpeg.

Uso: overlay.py <workdir> <spec.json> [reel_id ...]
Lê base/<id>.mp4 e base/<id>_palavras.json; grava finais/<id>_final.mp4.
Todas as coordenadas são do canvas 1080x1920; (x, y) é o CENTRO do elemento.
Tempos: número em segundos da saída, ou "w:<palavra>[#n][+/-ajuste]" para
ancorar na n-ésima ocorrência da palavra falada (ex.: "w:delivery", "w:conta#2+0.2").
"""
import json, math, os, re, subprocess, sys, unicodedata
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
FONT = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
FONT_BOLD = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
C = {"branco": (255, 255, 255, 255), "amarelo": (255, 212, 0, 255), "verde": (34, 197, 94, 255),
     "vermelho": (239, 68, 68, 255), "preto": (0, 0, 0, 255), "roxo": (147, 51, 234, 255),
     "card_preto": (0, 0, 0, 191), "card_branco": (255, 255, 255, 235), "cinza": (60, 60, 60, 255)}
SAFE = {"top": 220, "bottom": 1560, "left": 60, "right": 1020}


def col(c):
    if isinstance(c, str):
        return C[c]
    return tuple(c) if len(c) == 4 else tuple(c) + (255,)


@lru_cache(None)
def font(size, bold=False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT, size)


def norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9%]", "", s)


# ---------- easing / animação ----------
def ease_out_back(x, s=2.5):
    x -= 1
    return 1 + (s + 1) * x ** 3 + s * x ** 2


def ease_out_cubic(x):
    return 1 - (1 - x) ** 3


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def anim_state(el, t):
    """devolve (alpha, scale, dx, dy, rot) ou None se fora da janela"""
    t0, t1 = el["_t0"], el["_t1"]
    if t < t0 or t > t1:
        return None
    a, s, dx, dy, rot = 1.0, 1.0, 0.0, 0.0, el.get("rot", 0)
    din = el.get("dur_in", 0.22)
    p = clamp((t - t0) / din)
    kind = el.get("in", "pop")
    if kind == "pop":
        s = 0.4 + 0.6 * ease_out_back(p) if p < 1 else 1
        a = clamp(p * 3)
    elif kind == "stamp":
        s = 1.8 - 0.8 * ease_out_cubic(p)
        a = clamp(p * 2.5)
    elif kind in ("slide_l", "slide_r"):
        d = -1 if kind == "slide_l" else 1
        dx = d * 700 * (1 - ease_out_cubic(p))
        a = clamp(p * 2)
    elif kind == "slide_u":
        dy = 300 * (1 - ease_out_cubic(p))
        a = clamp(p * 2)
    elif kind == "fade":
        a = p
    if el.get("shake") and t - t0 < 0.45:
        k = (t - t0) * 60
        dx += 9 * math.sin(k * 1.7) * (1 - (t - t0) / 0.45)
        rot += 2.2 * math.sin(k * 1.3) * (1 - (t - t0) / 0.45)
    if el.get("pulse"):
        n, per = el["pulse"], 0.55
        tp = t - t0 - din
        if 0 < tp < n * per:
            s *= 1 + 0.07 * math.sin(math.pi * (tp % per) / per)
    for (pt0, pdur) in el.get("_pulses_at", []):
        if pt0 <= t < pt0 + pdur:
            s *= 1 + 0.08 * math.sin(math.pi * (t - pt0) / pdur)
    if el.get("wobble"):
        rot += 3 * math.sin((t - t0) * 5)
    dout = el.get("dur_out", 0.18)
    q = clamp((t1 - t) / dout)
    out = el.get("out", "fade")
    if q < 1:
        if out == "fade":
            a *= q
        elif out == "shrink":
            s *= 0.3 + 0.7 * q
            a *= q
            dy += 120 * (1 - q)
        elif out in ("slide_l", "slide_r"):
            d = -1 if out == "slide_l" else 1
            dx += d * 700 * (1 - q)
        elif out == "cut":
            pass
    # "murcha" num tempo intermediário (caixa A do A/B)
    if el.get("_murcha_at") is not None and t >= el["_murcha_at"]:
        m = clamp((t - el["_murcha_at"]) / 0.35)
        s *= 1 - 0.35 * ease_out_cubic(m)
        dy += 90 * ease_out_cubic(m)
        a *= 1 - 0.55 * m
    return a, s, dx, dy, rot


# ---------- desenho de sprites ----------
def text_size(txt, f, stroke=0):
    b = f.getbbox(txt, stroke_width=stroke)
    return b[2] - b[0], b[3] - b[1], b


def wrap(text, f, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if cur and text_size(t, f)[0] > maxw:
            lines.append(cur)
            cur = w
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


def draw_lines(lines, size, fill, stroke=10, stroke_fill="preto", hl=None, maxw=940, gap=0.12, align="center"):
    """lines: str (quebra automática) ou lista; hl: palavras (normalizadas) em amarelo"""
    f = font(size)
    if isinstance(lines, str):
        lines = sum((wrap(seg, f, maxw) for seg in lines.split("\n")), [])
    hl = {norm(x) for x in (hl or [])}
    lh = int(size * (1 + gap))
    acc = f.getbbox("A")[1] - f.getbbox("ÂÉÍ")[1]  # folga p/ acentos acima da caixa alta
    widths = [text_size(l, f, stroke)[0] for l in lines]
    wmax = max(widths) + 2 * stroke + 8
    im = Image.new("RGBA", (wmax, lh * len(lines) + 2 * stroke + 8 + acc), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    y = stroke + 4 + acc
    for l, wl in zip(lines, widths):
        x = (wmax - wl) // 2 if align == "center" else stroke + 4
        for i, word in enumerate(l.split(" ")):
            wtxt = word + (" " if i < len(l.split(" ")) - 1 else "")
            c = col("amarelo") if norm(word) in hl else col(fill)
            bb = f.getbbox(wtxt, stroke_width=stroke)
            d.text((x - bb[0], y - f.getbbox("Ay")[1]), wtxt, font=f, fill=c, stroke_width=stroke,
                   stroke_fill=col(stroke_fill))
            x += f.getlength(wtxt)
        y += lh
    return im


def rounded(im_w, im_h, fill, radius, outline=None, ow=0):
    im = Image.new("RGBA", (im_w, im_h), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, im_w - 1, im_h - 1], radius, fill=col(fill),
                                         outline=col(outline) if outline else None, width=ow)
    return im


def boxed(inner, fill, pad=(36, 22), radius=None, outline=None, ow=0, shadow=True):
    w, h = inner.width + 2 * pad[0], inner.height + 2 * pad[1]
    r = radius if radius is not None else h // 2
    im = Image.new("RGBA", (w + 12, h + 14), (0, 0, 0, 0))
    if shadow:
        im.alpha_composite(rounded(w, h, (0, 0, 0, 120), r), (8, 10))
    im.alpha_composite(rounded(w, h, fill, r, outline, ow), (0, 0))
    im.alpha_composite(inner, (pad[0], pad[1]))
    return im


def play_icon(size, color):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(im).polygon([(size * .18, size * .1), (size * .9, size * .5), (size * .18, size * .9)],
                               fill=col(color))
    return im


def check_icon(size, color="verde"):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([0, 0, size - 1, size - 1], fill=col(color))
    d.line([(size * .26, size * .52), (size * .44, size * .70), (size * .76, size * .32)], fill=col("branco"),
           width=max(4, size // 8), joint="curve")
    return im


def sprite(el):
    k = el["tipo"]
    if k in ("hook", "texto"):
        im = draw_lines(el["texto"], el.get("tam", 76), el.get("cor", "branco"), el.get("contorno", 12),
                        hl=el.get("destaque"), maxw=el.get("larg", 940))
        if el.get("caixa"):
            im = boxed(im, el["caixa"], pad=tuple(el.get("pad", (30, 16))), radius=el.get("raio", 26))
        return im
    if k in ("pill", "botao", "tarja"):
        tc = el.get("cor_texto", "branco")
        inner = draw_lines(el["texto"], el.get("tam", 56), tc, el.get("contorno", 0), maxw=el.get("larg", 900))
        if el.get("icone") == "play":
            ic = play_icon(int(el.get("tam", 56) * .9), tc)
            row = Image.new("RGBA", (ic.width + 18 + inner.width, max(ic.height, inner.height)), (0, 0, 0, 0))
            row.alpha_composite(ic, (0, (row.height - ic.height) // 2))
            row.alpha_composite(inner, (ic.width + 18, (row.height - inner.height) // 2))
            inner = row
        radius = 18 if k == "tarja" else None
        return boxed(inner, el.get("fundo", "verde"), pad=tuple(el.get("pad", (40, 22))), radius=radius,
                     outline=el.get("borda"), ow=el.get("borda_w", 0))
    if k == "selo":
        inner = draw_lines(el["texto"], el.get("tam", 50), el.get("cor_texto", "branco"), 0,
                           maxw=el.get("larg", 520))
        cor = el.get("fundo", "vermelho")
        im = boxed(inner, cor, pad=(34, 20), radius=14, outline="branco", ow=7, shadow=True)
        return im
    if k == "balao":
        inner = draw_lines(el["texto"], el.get("tam", 44), "preto", 0, maxw=el.get("larg", 420))
        pad = (34, 24)
        bw, bh = inner.width + 2 * pad[0], inner.height + 2 * pad[1]
        tail = el.get("cauda", "baixo-esq")
        im = Image.new("RGBA", (bw + 120, bh + 120), (0, 0, 0, 0))
        ox, oy = 60, 20
        d = ImageDraw.Draw(im)
        # cauda (fala = triângulo, pensamento = bolinhas)
        tx = ox + (bw * 0.2 if "esq" in tail else bw * 0.8)
        if el.get("pensamento"):
            for i, r in enumerate([20, 13, 8]):
                cx = tx + (-1 if "esq" in tail else 1) * (i * 26 + 10)
                cy = oy + bh + 14 + i * 24
                d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col("branco"), outline=col("preto"), width=4)
        else:
            sgn = -1 if "esq" in tail else 1
            d.polygon([(tx - 24, oy + bh - 6), (tx + 24, oy + bh - 6), (tx + sgn * 46, oy + bh + 58)],
                      fill=col("branco"), outline=col("preto"))
        d.rounded_rectangle([ox, oy, ox + bw, oy + bh], 40, fill=col("branco"), outline=col("preto"), width=6)
        if not el.get("pensamento"):  # emenda cauda
            d.polygon([(tx - 20, oy + bh - 8), (tx + 20, oy + bh - 8), (tx + (1 if 'dir' in tail else -1) * 38,
                                                                         oy + bh + 48)], fill=col("branco"))
        im.alpha_composite(inner, (ox + pad[0], oy + pad[1]))
        return im
    if k == "xis":
        s = el.get("tam", 200)
        im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for (a, b) in [((s * .12, s * .12), (s * .88, s * .88)), ((s * .88, s * .12), (s * .12, s * .88))]:
            d.line([a, b], fill=col("preto"), width=int(s * .22))
            d.line([a, b], fill=col("vermelho"), width=int(s * .14))
        return im
    if k == "relogio":
        s = el.get("tam", 150)
        lab = draw_lines(el.get("texto", ""), el.get("tam_texto", 54), "branco", 8)
        im = Image.new("RGBA", (max(s, lab.width), s + lab.height + 10), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        cx = im.width // 2
        d.ellipse([cx - s // 2, 0, cx + s // 2, s - 1], fill=col("branco"), outline=col("preto"), width=10)
        d.line([(cx, s // 2), (cx, s * .2)], fill=col("preto"), width=10)
        d.line([(cx, s // 2), (cx + s * .25, s * .62)], fill=col("vermelho"), width=8)
        im.alpha_composite(lab, ((im.width - lab.width) // 2, s + 10))
        return im
    if k == "chave":
        s = el.get("tam", 220)
        im = Image.new("RGBA", (s * 2, s * 2), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        c0 = s
        for r, a in [(s * .95, 40), (s * .75, 70), (s * .55, 110)]:  # brilho
            d.ellipse([c0 - r, c0 - r, c0 + r, c0 + r], fill=(255, 212, 0, a))
        g, ol = col("amarelo"), col("preto")
        d.ellipse([c0 - s * .55, c0 - s * .55, c0 - s * .05, c0 - s * .05], fill=g, outline=ol, width=8)
        d.ellipse([c0 - s * .40, c0 - s * .40, c0 - s * .20, c0 - s * .20], fill=(0, 0, 0, 0), outline=ol, width=6)
        d.line([(c0 - s * .15, c0 - s * .15), (c0 + s * .6, c0 + s * .6)], fill=ol, width=int(s * .16))
        d.line([(c0 - s * .15, c0 - s * .15), (c0 + s * .6, c0 + s * .6)], fill=g, width=int(s * .10))
        for f_ in (.35, .5):
            p = (c0 + s * f_, c0 + s * f_)
            d.line([p, (p[0] + s * .15, p[1] - s * .15)], fill=ol, width=int(s * .12))
            d.line([p, (p[0] + s * .15, p[1] - s * .15)], fill=g, width=int(s * .07))
        return im
    if k == "seta":
        lab = draw_lines(el.get("texto", ""), el.get("tam", 40), "branco", 7) if el.get("texto") else None
        s = el.get("tam_seta", 70)
        dirn = el.get("dir", "baixo")
        ar = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        d = ImageDraw.Draw(ar)
        pts = {"baixo": [(s * .5, s), (0, s * .45), (s * .3, s * .45), (s * .3, 0), (s * .7, 0), (s * .7, s * .45),
                         (s, s * .45)]}["baixo"]
        d.polygon(pts, fill=col(el.get("cor", "amarelo")), outline=col("preto"), width=5)
        ar = ar.rotate({"baixo": 0, "direita": 90, "esquerda": -90, "cima": 180}[dirn], expand=True)
        if not lab:
            return ar
        im = Image.new("RGBA", (ar.width + 14 + lab.width, max(ar.height, lab.height)), (0, 0, 0, 0))
        im.alpha_composite(lab, (0, (im.height - lab.height) // 2))
        im.alpha_composite(ar, (lab.width + 14, (im.height - ar.height) // 2))
        return im
    raise ValueError(f"tipo desconhecido: {k}")


# ---------- elementos dinâmicos ----------
def draw_placar(el, t):
    """lista que cresce item a item; cada item {'texto','t'}; opcional 'final': {'texto','t'}"""
    size = el.get("tam", 38)
    f = font(size)
    rows = []
    for it in el["itens"]:
        if t >= it["_t"]:
            rows.append(it)
    fin = el.get("final")
    lw = el.get("larg", 330)
    rh = int(size * 1.0)
    pad = 16
    lines_per = [wrap(it["texto"], f, lw - 2 * pad - (size + 12 if el.get("check") else 0)) for it in el["itens"]]
    height = sum(len(l) * rh + 2 * pad + 10 for l in lines_per) + 20
    im = Image.new("RGBA", (lw + 20, height + 140), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    y = 0
    for i, it in enumerate(el["itens"]):
        if t < it["_t"]:
            break
        p = clamp((t - it["_t"]) / 0.2)
        s = 0.5 + 0.5 * ease_out_back(p) if p < 1 else 1
        lines = lines_per[i]
        h = len(lines) * rh + 2 * pad
        row = Image.new("RGBA", (lw, h), (0, 0, 0, 0))
        rd = ImageDraw.Draw(row)
        rd.rounded_rectangle([0, 0, lw - 1, h - 1], 16, fill=col(el.get("fundo", "card_preto")))
        x0 = pad
        if el.get("check"):
            ic = check_icon(size + 4)
            row.alpha_composite(ic, (pad, (h - ic.height) // 2))
            x0 += size + 16
        yy = pad
        for li, line in enumerate(lines):
            m = re.match(r"^(\d+)\s+(.*)$", line) if li == 0 else None
            xx = x0
            if m:
                rd.text((xx, yy - f.getbbox("Ay")[1]), m.group(1), font=f, fill=col("amarelo"))
                xx += f.getlength(m.group(1) + " ")
                line = m.group(2)
            rd.text((xx, yy - f.getbbox("Ay")[1]), line, font=f, fill=col("branco"))
            yy += rh
        if s != 1:
            row = row.resize((max(1, int(row.width * s)), max(1, int(row.height * s))), Image.LANCZOS)
        row.putalpha(row.getchannel("A").point(lambda v: int(v * clamp(p * 3))))
        im.alpha_composite(row, ((lw - row.width) // 2, y + (h - row.height) // 2))
        y += h + 10
    if fin and t >= fin["_t"]:
        p = clamp((t - fin["_t"]) / 0.25)
        tag = boxed(draw_lines(fin["texto"], size + 4, "branco", 0, maxw=lw - 40), "verde", pad=(18, 12), radius=16)
        s = 0.5 + 0.5 * ease_out_back(p) if p < 1 else 1
        tag = tag.resize((max(1, int(tag.width * s)), max(1, int(tag.height * s))), Image.LANCZOS)
        im.alpha_composite(tag, (max(0, (lw - tag.width) // 2), min(im.height - tag.height, y + 6)))
    return im


def draw_barra(el, t):
    w, h = el.get("larg", 620), el.get("alt", 56)
    lab = draw_lines(el["texto"], el.get("tam", 40), "branco", 7)
    p = ease_out_cubic(clamp((t - el["_t0"] - 0.15) / el.get("enche", 1.2)))
    im = Image.new("RGBA", (max(w, lab.width) + 10, lab.height + h + 16), (0, 0, 0, 0))
    im.alpha_composite(lab, ((im.width - lab.width) // 2, 0))
    d = ImageDraw.Draw(im)
    x0, y0 = (im.width - w) // 2, lab.height + 8
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], h // 2, fill=(0, 0, 0, 190), outline=col("branco"), width=5)
    if p > 0.02:
        d.rounded_rectangle([x0 + 8, y0 + 8, x0 + 8 + int((w - 16) * p), y0 + h - 8], (h - 16) // 2,
                            fill=col(el.get("cor", "vermelho")))
    return im


def draw_contador(el, t):
    p = ease_out_cubic(clamp((t - el["_t0"]) / el.get("conta", 1.0)))
    n = int(round(el["de"] + (el["ate"] - el["de"]) * p))
    txt = el["texto"].replace("{n}", str(n))
    inner = draw_lines(txt, el.get("tam", 68), "branco", 0, maxw=el.get("larg", 700))
    return boxed(inner, el.get("fundo", "verde"), pad=(32, 18), radius=20)


def draw_legenda(el, t, groups):
    for g in groups:
        if g["t0"] <= t < g["t1"]:
            break
    else:
        return None
    size = el.get("tam", 56)
    f = font(size)
    stroke = 10
    words = g["words"]
    active = max([i for i, w in enumerate(words) if w["start"] <= t] or [-1])
    widths = [f.getlength(w["txt"]) for w in words]
    space = f.getlength(" ") * 1.35 + size * 0.06
    total = sum(widths) + space * (len(words) - 1)
    im = Image.new("RGBA", (int(total * 1.12) + 60, int(size * 1.6) + 40), (0, 0, 0, 0))
    x = (im.width - total) / 2
    base_y = 25 + size * 0.2
    for i, (w, wd) in enumerate(zip(words, widths)):
        on = i == active
        c = col("amarelo") if on else col("branco")
        sc = 1.0
        if on:
            p = clamp((t - w["start"]) / 0.08)
            sc = 1 + 0.08 * (1 + 0.6 * (1 - p)) if p < 1 else 1.08
        if sc != 1:
            fs = font(int(size * sc))
            ww = fs.getlength(w["txt"])
            ImageDraw.Draw(im).text((x + wd / 2 - ww / 2, base_y - (fs.size - size) * 0.6 - f.getbbox("Ay")[1]),
                                    w["txt"], font=fs, fill=c, stroke_width=stroke, stroke_fill=col("preto"))
        else:
            ImageDraw.Draw(im).text((x, base_y - f.getbbox("Ay")[1]), w["txt"], font=f, fill=c,
                                    stroke_width=stroke, stroke_fill=col("preto"))
        x += wd + space
    return im


def caption_groups(words, start, end, maxw=3, gap=0.45):
    ws = [w for w in words if w["start"] >= start - 0.01 and w["start"] < end]
    groups, cur = [], []
    for w in ws:
        txt = w["text"].upper().strip()
        txt = re.sub(r"[,.]+$", "", txt)
        item = {"txt": txt, "start": w["start"], "end": w["end"]}
        if cur and (len(cur) >= maxw or w["start"] - cur[-1]["end"] > gap or cur[-1].get("brk")):
            groups.append(cur)
            cur = []
        cur.append(item)
        if re.search(r"[.,?!]$", w["text"]):
            item["brk"] = True
    if cur:
        groups.append(cur)
    out = []
    for i, g in enumerate(groups):
        t0 = g[0]["start"]
        t1 = g[-1]["end"] + 0.25
        if i + 1 < len(groups):
            t1 = min(t1, groups[i + 1][0]["start"])
        t1 = min(t1, end)
        out.append({"t0": t0, "t1": t1, "words": g})
    return out


# ---------- tempo ----------
def resolve_time(v, words, dur):
    if isinstance(v, (int, float)):
        return float(v)
    if v == "fim":
        return dur
    m = re.match(r"^w:([^#+\-:]+)(?:#(\d+))?(?::(fim))?((?:[+\-][\d.]+)*)$", v)
    if not m:
        raise ValueError(f"tempo inválido: {v}")
    key, nth, fim = norm(m.group(1)), int(m.group(2) or 1), m.group(3)
    adj = sum(float(x) for x in re.findall(r"[+\-][\d.]+", m.group(4) or ""))
    hits = [w for w in words if norm(w["text"]) == key]
    if len(hits) < nth:
        raise ValueError(f"palavra não encontrada na fala: {v}")
    w = hits[nth - 1]
    return (w["end"] if fim else w["start"]) + adj


def render(workdir, reel):
    rid = reel["id"]
    meta = json.load(open(f"{workdir}/base/{rid}_palavras.json"))
    words, dur = meta["palavras"], meta["duracao"] + reel.get("hold", 0)
    els = reel["elementos"]
    for el in els:
        el["_t0"] = resolve_time(el.get("t0", 0), words, dur)
        el["_t1"] = min(dur, resolve_time(el.get("t1", "fim"), words, dur))
        if el.get("t1", "fim") == "fim":
            el["_t1"] = dur + 1  # nada some no último frame: o CTA fica firme até o fim
        for it in el.get("itens", []):
            it["_t"] = resolve_time(it["t"], words, dur)
        if el.get("final"):
            el["final"]["_t"] = resolve_time(el["final"]["t"], words, dur)
        if el.get("murcha_em") is not None:
            el["_murcha_at"] = resolve_time(el["murcha_em"], words, dur)
        el["_pulses_at"] = [(resolve_time(p, words, dur), 0.5) for p in el.get("pulsos_em", [])]
        el["_sprite"] = None
    leg = next((e for e in els if e["tipo"] == "legenda"), None)
    groups = caption_groups(words, leg["_t0"], leg["_t1"], leg.get("max_palavras", 3)) if leg else []
    os.makedirs(f"{workdir}/finais", exist_ok=True)
    out = f"{workdir}/finais/{rid}_final.mp4"
    tmp = out + ".part.mp4"
    nfr = int(math.ceil(dur * FPS))
    vf = "[0:v]"
    if reel.get("hold"):
        vf = f"[0:v]tpad=stop_mode=clone:stop_duration={reel['hold']}[b];[b]"
    af = ["-af", f"apad=pad_dur={reel['hold']}"] if reel.get("hold") else []
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", f"{workdir}/base/{rid}.mp4", "-f", "rawvideo", "-pix_fmt", "rgba",
           "-s", f"{W}x{H}", "-framerate", str(FPS), "-i", "-", "-filter_complex",
           f"{vf}[1:v]overlay=format=auto,format=yuv420p[v]", "-map", "[v]", "-map", "0:a", *af,
           "-t", f"{dur:.3f}", "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-profile:v", "high",
           "-r", str(FPS), "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-f", "mp4", tmp]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    blank = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for fi in range(nfr):
        t = fi / FPS
        frame = blank.copy()
        for el in sorted(els, key=lambda e: e.get("z", 0)):
            if el["tipo"] == "legenda":
                if not (el["_t0"] <= t <= el["_t1"]):
                    continue
                if any(o.get("esconde_legenda") and o["_t0"] <= t <= o["_t1"] for o in els):
                    continue
                spr, st = draw_legenda(el, t, groups), (1, 1, 0, 0, 0)
                if spr is None:
                    continue
            else:
                st = anim_state(el, t)
                if st is None:
                    continue
                k = el["tipo"]
                if k == "placar":
                    spr = draw_placar(el, t)
                elif k == "barra":
                    spr = draw_barra(el, t)
                elif k == "contador":
                    spr = draw_contador(el, t)
                else:
                    if el["_sprite"] is None:
                        el["_sprite"] = sprite(el)
                    spr = el["_sprite"]
            a, s, dx, dy, rot = st
            if a <= 0.01:
                continue
            im = spr
            if el.get("riscar_em") is not None:
                rt = resolve_time(el["riscar_em"], words, dur)
                if t >= rt:
                    im = im.copy()
                    p = clamp((t - rt) / 0.25)
                    dd = ImageDraw.Draw(im)
                    y = im.height * 0.42
                    dd.line([(im.width * .12, y), (im.width * (.12 + .76 * p), y)], fill=col("vermelho"), width=14)
            if s != 1 or rot:
                im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.BICUBIC)
                if rot:
                    im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
            if a < 1:
                im = im.copy()
                im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
            x = int(el.get("x", 540) + dx - im.width / 2)
            y = int(el.get("y", 960) + dy - im.height / 2)
            paste_clip(frame, im, x, y)
        pr.stdin.write(frame.tobytes())
    pr.stdin.close()
    if pr.wait() != 0:
        raise RuntimeError(f"ffmpeg falhou em {rid}")
    os.replace(tmp, out)
    return out, dur


def paste_clip(frame, im, x, y):
    l, t = max(0, x), max(0, y)
    r, b = min(W, x + im.width), min(H, y + im.height)
    if r <= l or b <= t:
        return
    frame.alpha_composite(im.crop((l - x, t - y, r - x, b - y)), (l, t))


if __name__ == "__main__":
    workdir, spec = sys.argv[1], json.load(open(sys.argv[2]))
    only = set(sys.argv[3:])
    for reel in spec["reels"]:
        if only and reel["id"] not in only:
            continue
        if not reel.get("elementos"):
            print(f"{reel['id']}: sem elementos no spec, pulando")
            continue
        out, d = render(workdir, reel)
        print(f"{reel['id']}: {d:.2f}s -> {out}")
