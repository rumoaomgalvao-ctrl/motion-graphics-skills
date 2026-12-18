#!/usr/bin/env python3
"""Render dos vídeos GERADOS no estilo SPEC v4 (pack 2026-12-18 em diante).

Uso: render_v4.py <workdir> <spec.json> [reel_id ...]
Lê base/<id>.mp4 + base/<id>_palavras.json, desenha os elementos de spec.reels[].v4
quadro a quadro (Pillow) e compõe com ffmpeg em finais/<id>_final.mp4.

Tempos: segundos da saída ou "w:<palavra>[#n][:fim][+/-aj]" (igual overlay.py).
Tipos de elemento:
  headline  {linhas, destaque, t0, t1}            topo y=118, some com fade 200ms
  legenda   {t0, t1, y, chaves, impacto, size}    1-3 palavras, pop, chave amarela, impacto dourado
  marca     {}                                    @conquiste.independencia x64 y1508
  chip      {txt, x, y, t0, t1, fundo, fill, size, icone, riscar_em, carimbo_em, carimbo}
  placar    {itens:[{rot, valor, t}], total:{txt, t}, x, y, t1, cor_rot}   grade de colunas
  texto     {linhas, x, y, size, fill, destaque, cor_destaque, t0, t1, ancora}
  balao     {linhas, x, y, t0, t1, cauda}
  coracao   {x, y, size, t0, t1}
  barra     {rot, y, t0, t1, ate, w, h}               barra que esvazia
  sticker   {img, x, y, w, t0, t1, rot}             objeto recortado das folhas (stickers.py)
MOVIMENTO (todos menos legenda/marca): v4.movimento — entra deslizando de `de` (baixo|cima|esq|dir) com
escala 0.86->1, deriva/respira em senoide e sai deslizando; TUDO ease-in-out (acelera e freia devagar).
Transições (reel["transicoes"]): [{"t": s, "tipo": "whip"}] borrão horizontal de 4 quadros no vídeo
de base + flash creme no overlay, centrados na virada de cena (não muda tempo nem áudio).
"""
import json, math, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw  # noqa: E402
import v4  # noqa: E402
from overlay import resolve_time  # noqa: E402

W, H, FPS = v4.W, v4.H, v4.FPS


def prep(el, words, dur):
    el["_t0"] = resolve_time(el.get("t0", 0), words, dur)
    t1 = el.get("t1", "fim")
    el["_t1"] = dur + 1 if t1 == "fim" else resolve_time(t1, words, dur)
    for k in ("riscar_em", "carimbo_em"):
        if el.get(k) is not None:
            el["_" + k] = resolve_time(el[k], words, dur)
    for it in el.get("itens", []):
        it["_t"] = resolve_time(it["t"], words, dur)
    if el.get("total"):
        el["total"]["_t"] = resolve_time(el["total"]["t"], words, dur)
    el["_cache"] = {}


def _fase(el):
    """fase da deriva por elemento, pra nada flutuar em sincronia"""
    return ((el.get("x", 540) * 7 + el.get("y", 0) * 3) % 628) / 100.0


def desenha(frame, el, t, groups):
    k = el["tipo"]
    if k == "marca":
        if "m" not in el["_cache"]:
            el["_cache"]["m"] = v4.marca()
        v4.cola(frame, el["_cache"]["m"], 64, 1508, "esq-topo")
        return
    if k == "legenda":
        if not (el["_t0"] <= t <= el["_t1"]):
            return
        for g in groups:
            if g["t0"] <= t < g["t1"]:
                im = v4.legenda_sprite(g, t, el["_chaves"], el.get("size", 72), pop=el.get("pop", True))
                v4.cola(frame, im, 540, el.get("y", 1330))
                return
        return
    if k == "headline":
        if not (el["_t0"] <= t <= el["_t1"]):
            return
        if "s" not in el["_cache"]:
            el["_cache"]["s"] = v4.texto(el["linhas"], 76, 900, fill="creme", stroke=12, destaque=el.get("destaque"),
                                         cor_destaque="amarelo", lh=92, sombra=(0, 6, 140))
        a, s, dx, dy = v4.movimento(t, el["_t0"], el["_t1"], el.get("de", "cima"), _fase(el))
        v4.cola(frame, v4.escala(el["_cache"]["s"], s), 540 + dx * 0.5, el.get("y", 118) + dy * 0.6, "topo", a)
        return
    a, s, dx, dy = v4.movimento(t, el["_t0"], el["_t1"], el.get("de", "baixo"), _fase(el))
    if a <= 0:
        return
    if k == "chip":
        im = el["_cache"].get("s")
        if im is None:
            im = el["_cache"]["s"] = v4.chip(el["txt"], el.get("size", 44), el.get("fundo", "fundo"),
                                             el.get("fill", "creme"), icone=el.get("icone"), borda=el.get("borda"))
        if el.get("_riscar_em") is not None and t >= el["_riscar_em"]:
            im = im.copy()
            p = v4.ease_in_out_cubic((t - el["_riscar_em"]) / 0.4)
            d = ImageDraw.Draw(im)
            y = im.height * 0.5
            d.line([(im.width * .08, y), (im.width * (.08 + .84 * p), y)], fill=v4.cor("alerta"), width=10)
            im.putalpha(im.getchannel("A").point(lambda v: int(v * (1 - 0.35 * p))))
        v4.cola(frame, v4.escala(im, s), el["x"] + dx, el["y"] + dy, alpha=a)
        if el.get("_carimbo_em") is not None and t >= el["_carimbo_em"]:
            c = el["_cache"].get("c")
            if c is None:
                c = el["_cache"]["c"] = v4.chip(el.get("carimbo", "CANCELADO"), 30, "sucesso", "branco",
                                                pad=(24, 10), icone="check")
            p = v4.ease_in_out_cubic((t - el["_carimbo_em"]) / 0.4)
            sc = 1.35 - 0.35 * p
            c2 = v4.escala(c, sc).rotate(-6, expand=True, resample=Image.BICUBIC)
            v4.cola(frame, c2, el["x"] + el.get("carimbo_dx", 120) + dx, el["y"] + 30 + dy, alpha=p * a)
        return
    if k == "texto":
        im = el["_cache"].get("s")
        if im is None:
            im = el["_cache"]["s"] = v4.texto(el["linhas"], el.get("size", 72), el.get("peso", 900),
                                              fill=el.get("fill", "creme"), stroke=el.get("stroke", 12),
                                              destaque=el.get("destaque"), cor_destaque=el.get("cor_destaque", "dourado"))
        v4.cola(frame, v4.escala(im, s), el.get("x", 540) + dx, el["y"] + dy, el.get("ancora", "centro"), a)
        return
    if k == "balao":
        im = el["_cache"].get("s") or el["_cache"].setdefault("s", v4.balao(el["linhas"], el.get("size", 46),
                                                                           cauda=el.get("cauda", "baixo-esq")))
        v4.cola(frame, v4.escala(im, s), el["x"] + dx, el["y"] + dy, alpha=a)
        return
    if k == "coracao":
        im = el["_cache"].get("s") or el["_cache"].setdefault("s", v4.coracao(el.get("size", 120)))
        beat = 1 + 0.08 * (0.5 - 0.5 * math.cos((t - el["_t0"]) * 2 * math.pi / 0.9))
        v4.cola(frame, v4.escala(im, s * beat), el["x"] + dx, el["y"] + dy, alpha=a)
        return
    if k == "placar":
        cols = el["itens"]
        n = len(cols)
        cw = el.get("col_w", 300)
        x0 = el.get("x", 540) - cw * (n - 1) / 2
        for i, it in enumerate(cols):
            if t < it["_t"]:
                continue
            pa, ps, pdx, pdy = v4.movimento(t, it["_t"], el["_t1"], "baixo", _fase(el) + i)
            key = ("c", i)
            if key not in el["_cache"]:
                el["_cache"][key] = (v4.chip(it["rot"], 36, it.get("fundo", "vilao"), "branco", pad=(24, 14)),
                                     v4.texto([it["valor"]], 58, 900, fill="creme", stroke=10))
            rot, val = el["_cache"][key]
            v4.cola(frame, v4.escala(rot, ps), x0 + i * cw + pdx, el["y"] + pdy, alpha=min(a, pa))
            v4.cola(frame, v4.escala(val, ps), x0 + i * cw + pdx, el["y"] + 82 + pdy, alpha=min(a, pa))
        tot = el.get("total")
        if tot and t >= tot["_t"]:
            pa, ps, pdx, pdy = v4.movimento(t, tot["_t"], el["_t1"], "baixo", _fase(el) + 9)
            if "t" not in el["_cache"]:
                el["_cache"]["t"] = v4.texto([tot["txt"]], 70, 900, fill="dourado", stroke=12)
            v4.cola(frame, v4.escala(el["_cache"]["t"], ps), el.get("x", 540) + pdx, el["y"] + 168 + pdy,
                    alpha=min(a, pa))
        return
    if k == "barra":
        # rótulo + barra que esvazia de 100% até el["ate"] entre t0 e t1 (ex.: cofrinho esvaziando)
        bw, bh = el.get("w", 700), el.get("h", 46)
        if "r" not in el["_cache"]:
            el["_cache"]["r"] = v4.chip(el["rot"], 36, "fundo", "creme", pad=(24, 12))
        x0, y0 = 540 - bw / 2, el["y"]
        v4.cola(frame, v4.escala(el["_cache"]["r"], s), 540 + dx, y0 - 46 + dy, alpha=a)
        p = v4.ease_in_out_cubic((t - el["_t0"]) / max(0.1, (el["_t1"] - el["_t0"]) * 0.9))
        fr = 1 - (1 - el.get("ate", 0.15)) * p
        lay = Image.new("RGBA", (bw + 16, bh + 16), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        d.rounded_rectangle([0, 0, bw + 15, bh + 15], 18, fill=(0, 0, 0, 200))
        c = v4.cor("sucesso") if fr > 0.5 else (v4.cor("dourado") if fr > 0.3 else v4.cor("alerta"))
        d.rounded_rectangle([8, 8, 8 + max(bh, int(bw * fr)), 8 + bh], 14, fill=c)
        v4.cola(frame, v4.escala(lay, s), 540 + dx, y0 + bh / 2 + 8 + dy, alpha=a)
        return
    if k == "sticker":
        if not (el["_t0"] <= t <= el["_t1"]):
            return
        if "im" not in el["_cache"]:
            im = Image.open(el["img"]).convert("RGBA")
            w = el.get("w", 300)
            im = im.resize((w, int(im.height * w / im.width)), Image.LANCZOS)
            if el.get("rot"):
                im = im.rotate(el["rot"], resample=Image.BICUBIC, expand=True)
            el["_cache"]["im"] = im
        im = el["_cache"]["im"]
        a, s_, dx, dy = v4.movimento(t, el["_t0"], el["_t1"], el.get("de", "baixo"), _fase(el))
        q = max(0.05, round(s_ * 100) / 100)
        key = ("s", q)
        if key not in el["_cache"]:
            el["_cache"][key] = im if q == 1 else im.resize((max(1, int(im.width * q)), max(1, int(im.height * q))),
                                                         Image.BILINEAR)
        v4.cola(frame, el["_cache"][key], el["x"] + dx * 1.3, el["y"] + dy * 1.3, alpha=a)
        return
    if k == "flash":
        d = abs(t - el["_t0"])
        if d <= 0.1:
            a = int(255 * 0.32 * (1 - d / 0.1))
            frame.alpha_composite(Image.new("RGBA", (W, H), (255, 249, 236, a)))
        return
    raise ValueError(f"tipo desconhecido: {k}")


def render(workdir, reel):
    rid = reel["id"]
    meta = json.load(open(f"{workdir}/base/{rid}_palavras.json"))
    words, dur = meta["palavras"], meta["duracao"] + reel.get("hold", 0)
    els = list(reel["v4"])
    tr = reel.get("transicoes", [])
    # flash por cima de tudo (z alto) em cada virada com transição
    els += [{"tipo": "flash", "t0": x["t"], "t1": x["t"] + 0.2, "z": 99} for x in tr]
    groups = []
    for el in els:
        prep(el, words, dur)
        if el["tipo"] == "legenda":
            el["_chaves"] = {v4.norm(c) for c in el.get("chaves", [])}
            groups = v4.grupos_legenda(words, el["_t0"], min(el["_t1"], dur), impacto=el.get("impacto", []),
                                       size=el.get("size", 72))
            el["_groups"] = groups
    os.makedirs(f"{workdir}/finais", exist_ok=True)
    out = f"{workdir}/finais/{rid}_final.mp4"
    tmp = out + ".part.mp4"
    nfr = int(math.ceil(dur * FPS))
    vf = "[0:v]"
    if tr:
        en = "+".join(f"between(t,{x['t'] - 0.067:.3f},{x['t'] + 0.067:.3f})" for x in tr)
        vf = f"[0:v]avgblur=sizeX=48:sizeY=1:enable='{en}'[w];[w]"
    # limitador final: o AAC sobe o true peak ~0.6 dB acima do que sai do loudnorm (pack 12-18: -0.4 dBTP)
    lim = "alimiter=limit=0.75:attack=1:release=60:level=0"
    af = ["-af", lim]
    if reel.get("hold"):
        vf = f"[0:v]tpad=stop_mode=clone:stop_duration={reel['hold']}[b];[b]"
        af = ["-af", f"apad=pad_dur={reel['hold']},{lim}"]
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", f"{workdir}/base/{rid}.mp4", "-f", "rawvideo", "-pix_fmt", "rgba",
           "-s", f"{W}x{H}", "-framerate", str(FPS), "-i", "-", "-filter_complex",
           f"{vf}[1:v]overlay=format=auto,format=yuv420p[v]", "-map", "[v]", "-map", "0:a", *af,
           "-t", f"{dur:.3f}", "-c:v", "libx264", "-profile:v", "high", "-level", "4.1", "-crf", "18",
           "-preset", "medium", "-maxrate", "12M", "-bufsize", "24M", "-r", str(FPS),
           "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-f", "mp4", tmp]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    blank = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for fi in range(nfr):
        t = fi / FPS
        frame = blank.copy()
        for el in sorted(els, key=lambda e: e.get("z", 0)):
            desenha(frame, el, t, el.get("_groups", groups))
        pr.stdin.write(frame.tobytes())
    pr.stdin.close()
    if pr.wait() != 0:
        raise RuntimeError(f"ffmpeg falhou em {rid}")
    os.replace(tmp, out)
    return out, dur, groups


if __name__ == "__main__":
    workdir, spec = sys.argv[1], json.load(open(sys.argv[2]))
    only = set(sys.argv[3:])
    for reel in spec["reels"]:
        if (only and reel["id"] not in only) or not reel.get("v4"):
            continue
        out, d, g = render(workdir, reel)
        print(f"{reel['id']}: {d:.2f}s, {len(g)} chunks de legenda -> {out}")
