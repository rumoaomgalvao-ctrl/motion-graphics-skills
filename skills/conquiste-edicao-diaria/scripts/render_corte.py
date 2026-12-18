#!/usr/bin/env python3
"""Corte React (SPEC v4 §2): fonte em cima (face-track 1080x1114), Vitinho react embaixo
(PNG alpha limpo, idle vivo), legenda na divisa, punch zoom, números falados, pausa com
freeze, fala final do Vitinho e pergunta binária congelada (loop).

Uso: render_corte.py <workdir> <corte.json>

corte.json:
{
 "id": "C01_primo-alugar-ou-comprar",
 "bruto": "bruto/primo_CRU_LEVE.mp4", "palavras": "stt-bruto/primo.json", "faces": "stt-bruto/faces.json",
 "trechos": [[5.54, 10.58], ...],            # em segundos da fonte (cortes por frase)
 "pausa_max": 0.35, "pausa_alvo": 0.18,      # pausas > max viram alvo
 "cortes_extra": [[6.62, 7.20]],              # hesitações a remover (fonte)
 "faixa_proibida": {"ate": 20.0, "y_max": 585},  # tarja queimada na fonte: o crop não desce dela
 "headline": {"linhas": [...], "destaque": [...], "t1": 3.2},
 "chaves": [...], "impacto": [...],
 "numeros": [{"txt": "10", "sub": "ANOS", "w": "10,"}, ...],   # palavra-gatilho na fonte (texto exato)
 "punch": [{"w": "morrer,", "pico": 1.08}, ...],
 "reacts": [{"img": "react/REACT-01..png", "ate": 3.2 | "w:palavra"}, ...],
 "pausa": 0.6,
 "final": {"img": "react/REACT-05..png", "fala": "...", "dur": 10.0, "voz": null, "voz_palavras": null},
 "pergunta": {"linhas": ["TÁ JUNTANDO", "OU PAGANDO?"], "destaque": ["JUNTANDO"], "dur": 1.4},
 "credito": "Fonte: Primo Pobre (YouTube)"
}
"""
import json, math, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
from PIL import Image, ImageFilter  # noqa: E402
import v4  # noqa: E402

W, H, FPS = v4.W, v4.H, v4.FPS
TOP_H = 1114
SW, SH = 1280, 720


# ---------- corte ----------
def monta_trechos(cfg, words):
    """intervalos mantidos na fonte, com pausas comprimidas e hesitações removidas"""
    keep = []
    for a, b in cfg["trechos"]:
        ws = [w for w in words if a - 0.05 <= w["start"] and w["end"] <= b + 0.05]
        cur = [ws[0]["start"] - 0.08, None]
        for w0, w1 in zip(ws, ws[1:]):
            gap = w1["start"] - w0["end"]
            if gap > cfg.get("pausa_max", 0.35):
                meio = cfg.get("pausa_alvo", 0.18) / 2
                cur[1] = w0["end"] + meio
                keep.append(cur)
                cur = [w1["start"] - meio, None]
        cur[1] = ws[-1]["end"] + 0.12
        keep.append(cur)
    for ca, cb in cfg.get("cortes_extra", []):
        novo = []
        for a, b in keep:
            if ca >= b or cb <= a:
                novo.append([a, b])
            else:
                if ca > a:
                    novo.append([a, ca])
                if cb < b:
                    novo.append([cb, b])
        keep = novo
    # snap para a grade de quadros de saída
    out, t = [], 0.0
    for a, b in keep:
        n = max(1, round((b - a) * FPS))
        out.append({"a": a, "b": a + n / FPS, "o": t, "n": n})
        t += n / FPS
    return out, t


def src2out(segs, ts):
    for s in segs:
        if s["a"] - 1e-3 <= ts <= s["b"] + 1e-3:
            return s["o"] + (ts - s["a"])
    return None


def remapeia(words, segs):
    out = []
    for w in words:
        a, b = src2out(segs, w["start"]), src2out(segs, w["end"])
        if a is None or b is None:  # palavra cortada pela borda do trecho: fora da legenda
            continue
        out.append({**w, "start": a, "end": b, "src": w["start"]})
    return out


# ---------- face track ----------
def trilha(faces, dur):
    a = np.array(faces)
    ts = np.arange(0, dur + 0.5, 1 / FPS)
    def suave(col):
        v = np.interp(ts, a[:, 0], a[:, col])
        k = 9  # mediana ~0.3s contra falsos positivos
        pad = np.pad(v, k, mode="edge")
        v = np.array([np.median(pad[i:i + 2 * k + 1]) for i in range(len(v))])
        g = np.exp(-np.linspace(-2.5, 2.5, 31) ** 2)
        g /= g.sum()
        return np.convolve(np.pad(v, 15, mode="edge"), g, mode="valid")
    return ts, suave(1), suave(2)


# ---------- zoom ----------
def zoom_em(t, eventos):
    z = 1.0
    for e in eventos:
        d = t - e["t"]
        if d < 0:
            continue
        sub, hold, desce = e.get("sobe", 0.22), e.get("hold", 0.9), e.get("desce", 0.3)
        if d < sub:
            v = v4.ease_out_cubic(d / sub)
        elif d < sub + hold:
            v = 1
        elif d < sub + hold + desce:
            v = 1 - v4.ease_out_cubic((d - sub - hold) / desce)
        else:
            continue
        z = max(z, 1 + (e["pico"] - 1) * v)
    return z


# ---------- react ----------
def limpa_react(path, alvo_h, corte=0.70):
    """maior componente do alpha (tira membros vizinhos), despill de verde, corte do peito pra cima"""
    import cv2
    im = np.array(Image.open(path).convert("RGBA")).astype(np.int32)
    a = im[:, :, 3]
    n, lab, st, _ = cv2.connectedComponentsWithStats((a > 100).astype(np.uint8), 8)
    if n > 1:
        big = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
        m = cv2.dilate((lab == big).astype(np.uint8), np.ones((5, 5), np.uint8))
        a = a * m
    r, g, b = im[:, :, 0], im[:, :, 1], im[:, :, 2]
    lim = np.maximum(r, b)
    g = np.where(g > lim, lim, g)  # despill
    a = np.where(a < 40, 0, a)
    # borda: come 1px do alpha pra sumir a franja
    a = cv2.erode(a.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.int32)
    out = np.dstack([r, g, b, a]).clip(0, 255).astype(np.uint8)
    ys, xs = np.where(out[:, :, 3] > 0)
    out = out[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    hh = int(out.shape[0] * corte)
    out = out[:hh]
    im = Image.fromarray(out, "RGBA")
    s = alvo_h / im.height
    return im.resize((int(im.width * s), alvo_h), Image.LANCZOS)


# ---------- áudio ----------
def audio(workdir, cfg, segs, dur_total, tmp):
    src = f"{workdir}/{cfg['bruto']}"
    parts, labels = [], []
    for i, s in enumerate(segs):
        d = s["n"] / FPS
        parts.append(f"[0:a]atrim={s['a']:.4f}:{s['a'] + d:.4f},asetpts=N/SR/TB,"
                     f"afade=t=in:d=0.008,afade=t=out:st={max(0, d - 0.012):.4f}:d=0.012[a{i}]")
        labels.append(f"[a{i}]")
    cadeia = "highpass=f=70,deesser=i=0.25,acompressor=threshold=-18dB:ratio=3:attack=10:release=150:makeup=2"
    fc = ";".join(parts) + ";" + "".join(labels) + f"concat=n={len(segs)}:v=0:a=1,{cadeia}[v]"
    voz = f"{tmp}/voz.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-filter_complex", fc, "-map", "[v]",
                    "-ar", "48000", "-ac", "2", voz], check=True)
    fala = cfg["final"].get("voz")
    if fala:  # voz do Vitinho gerada (aprovada): +1 dB sobre o Primo, depois da pausa
        silencio = segs[-1]["o"] + segs[-1]["n"] / FPS + cfg["pausa"]
        mix = f"{tmp}/mix.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", voz, "-i", f"{workdir}/{fala}", "-filter_complex",
                        f"[1:a]{cadeia},volume=1dB,adelay={int(silencio * 1000)}|{int(silencio * 1000)}[f];"
                        f"[0:a][f]amix=inputs=2:normalize=0[m]", "-map", "[m]", "-ar", "48000", mix], check=True)
        voz = mix
    # loudnorm em 2 passes
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", voz, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True)
    js = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
    ln = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:"
          f"measured_LRA={js['input_lra']}:measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true")
    final = f"{tmp}/audio.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", voz, "-af", f"{ln},aresample=48000,apad",
                    "-t", f"{dur_total:.3f}", "-ar", "48000", final], check=True)
    return final


# ---------- quadros da fonte ----------
def leitor(path):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-vf", f"fps={FPS}", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    idx, fr = -1, None
    def pega(i):
        nonlocal idx, fr
        while idx < i:
            buf = p.stdout.read(SW * SH * 3)
            if len(buf) < SW * SH * 3:
                return fr
            fr = np.frombuffer(buf, np.uint8).reshape(SH, SW, 3)
            idx += 1
        return fr
    return pega


def topo(fr, ts, z, trk, cfg):
    import cv2
    tt, tx, ty = trk
    k = min(len(tt) - 1, int(ts * FPS))
    hc = 545 / z
    wc = hc * W / TOP_H
    cx = min(max(tx[k], wc / 2), SW - wc / 2)
    ymax = SH
    fp = cfg.get("faixa_proibida")
    if fp and ts < fp["ate"]:
        ymax = fp["y_max"]
    top = min(max(ty[k] - 0.37 * hc, 0), ymax - hc)
    x0, y0 = cx - wc / 2, top
    M = np.float32([[W / wc, 0, -x0 * W / wc], [0, TOP_H / hc, -y0 * TOP_H / hc]])
    return cv2.warpAffine(fr, M, (W, TOP_H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)


def resolve(v, words):
    if isinstance(v, (int, float)):
        return float(v)
    key = v[2:] if v.startswith("w:") else v
    nth = 1
    if "#" in key:
        key, nth = key.split("#")
        nth = int(nth)
    hits = [w for w in words if v4.norm(w["text"]) == v4.norm(key)]
    if len(hits) < nth:
        raise ValueError(f"palavra não encontrada no corte: {v}")
    return hits[nth - 1]["start"]


def palavras_sinteticas(fala, t0, dur):
    toks = fala.split()
    pesos = [len(t) + 2 for t in toks]
    tot = sum(pesos)
    out, t = [], t0
    for tk, p in zip(toks, pesos):
        d = dur * p / tot
        out.append({"text": tk, "start": t, "end": t + d * 0.9})
        t += d
    return out


def chunks_fala_sem_voz(fala, t0, dur, minimo=0.72, maxpx=900):
    """fala sem áudio: até 3 palavras por chunk, quebra só em fim de frase, e cada chunk
    fica no ar pelo menos `minimo` s (regra de leitura >= 0.70 s)."""
    import re
    f = v4.fonte(72)
    toks = fala.split()
    gs, cur = [], []
    for tk in toks:
        txt = re.sub(r"[,.;:…]+$", "", tk.upper())
        if cur and (len(cur) >= 3 or v4.largura(" ".join(c for c in cur + [txt]), f) > maxpx):
            gs.append(cur)
            cur = []
        cur.append(txt)
        if re.search(r"[.?!:]$", tk):
            gs.append(cur)
            cur = []
    if cur:
        gs.append(cur)
    pesos = [sum(len(w) for w in g) + 4 for g in gs]
    livre = dur - minimo * len(gs)
    if livre < 0:
        raise ValueError(f"fala final precisa de {minimo * len(gs):.2f}s pra {len(gs)} chunks legíveis; dur={dur:.2f}")
    ds = [minimo + livre * p / sum(pesos) for p in pesos]
    out, t = [], t0
    for g, d in zip(gs, ds):
        out.append({"t0": t, "t1": t + d, "imp": False,
                    "words": [{"txt": w, "start": t, "end": t + d, "imp": False} for w in g]})
        t += d
    return out


def render(workdir, cfg):
    words = json.load(open(f"{workdir}/{cfg['palavras']}"))["words"]
    for w in words:
        for a, b in cfg.get("correcoes", {}).items():
            w["text"] = w["text"].replace(a, b)
    segs, tp = monta_trechos(cfg, words)
    ow = remapeia(words, segs)
    ow = [w for w in ow if w["start"] < tp]
    t_pausa = tp
    t_fala = tp + cfg["pausa"]
    fin = cfg["final"]
    t_perg = t_fala + fin["dur"]
    dur = t_perg + cfg["pergunta"]["dur"]
    trk = trilha(json.load(open(f"{workdir}/{cfg['faces']}")), 60)

    eventos = [{"t": 0, "pico": 1.06, "sobe": 0.01, "hold": 0.4}]
    for p in cfg["punch"]:
        eventos.append({"t": resolve(p["w"], ow), "pico": p["pico"], "hold": p.get("hold", 0.9)})
    reacts = []
    for r in cfg["reacts"]:
        reacts.append({"im": limpa_react(f"{workdir}/{r['img']}", 740), "ate": resolve(r["ate"], ow) if isinstance(r["ate"], str) else r["ate"]})
    vit = limpa_react(f"{workdir}/{fin['img']}", 1120)
    numeros = []
    for n in cfg.get("numeros", []):
        t0 = resolve(n["w"], ow)
        numeros.append({"t0": t0, "txt": n["txt"], "sub": n.get("sub")})
    for i, n in enumerate(numeros):
        n["t1"] = min(n["t0"] + 1.2, numeros[i + 1]["t0"]) if i + 1 < len(numeros) and numeros[i + 1]["t0"] < n["t0"] + 1.2 else n["t0"] + 1.2
        im = v4.texto([n["txt"]], 120, 900, fill="dourado", stroke=12)
        if n["sub"]:
            s2 = v4.texto([n["sub"]], 44, 900, fill="creme", stroke=8)
            c = Image.new("RGBA", (max(im.width, s2.width), im.height + s2.height - 20), (0, 0, 0, 0))
            c.alpha_composite(im, ((c.width - im.width) // 2, 0))
            c.alpha_composite(s2, ((c.width - s2.width) // 2, im.height - 20))
            im = c
        n["im"] = im

    chaves = {v4.norm(c) for c in cfg.get("chaves", [])}
    grupos = v4.grupos_legenda(ow, 0, tp, impacto=cfg.get("impacto", []))
    fw = palavras_sinteticas(fin["fala"], t_fala + 0.35, fin["dur"] - 0.5) if not fin.get("voz_palavras") else \
        [{**w, "start": w["start"] + t_fala, "end": w["end"] + t_fala} for w in json.load(open(f"{workdir}/{fin['voz_palavras']}"))["words"]]
    if fin.get("voz_palavras"):
        grupos_f = v4.grupos_legenda(fw, t_fala, t_perg, impacto=cfg.get("impacto_final", []))
    else:
        grupos_f = chunks_fala_sem_voz(fin["fala"], t_fala + 0.35, fin["dur"] - 0.45)
    chaves_f = {v4.norm(c) for c in cfg.get("chaves_final", [])}

    hl = cfg["headline"]
    hl_im = v4.texto(hl["linhas"], 76, 900, fill="creme", stroke=12, destaque=hl.get("destaque"), lh=92)
    perg = cfg["pergunta"]
    perg_im = v4.texto(perg["linhas"], 96, 900, fill="creme", stroke=14, destaque=perg.get("destaque"),
                       cor_destaque="dourado", lh=118)
    marca = v4.marca()
    cred = v4.texto([cfg["credito"]], 32, 800, fill="marca", stroke=6, sombra=None, align="left")
    fundo = Image.new("RGBA", (W, H), v4.cor("fundo"))

    tmp = f"{workdir}/tmp_{cfg['id']}"
    os.makedirs(tmp, exist_ok=True)
    aud = audio(workdir, cfg, segs, dur, tmp)
    os.makedirs(f"{workdir}/finais", exist_ok=True)
    out = f"{workdir}/finais/{cfg['id']}_final.mp4"
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-framerate", str(FPS), "-i", "-", "-i", aud, "-map", "0:v", "-map", "1:a",
           "-c:v", "libx264", "-profile:v", "high", "-level", "4.1", "-pix_fmt", "yuv420p", "-crf", "18",
           "-preset", "medium", "-maxrate", "12M", "-bufsize", "24M", "-c:a", "aac", "-b:a", "192k",
           "-ar", "48000", "-t", f"{dur:.3f}", "-movflags", "+faststart", out + ".part.mp4"]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    pega = leitor(f"{workdir}/{cfg['bruto']}")
    nfr = int(math.ceil(dur * FPS))
    congelado = None
    log = {"trechos_fonte": [[round(s["a"], 2), round(s["b"], 2)] for s in segs], "dur_fonte_no_corte": round(tp, 2),
           "pausa": [round(t_pausa, 2), round(t_fala, 2)], "fala_final": [round(t_fala, 2), round(t_perg, 2)],
           "pergunta": [round(t_perg, 2), round(dur, 2)], "duracao": round(dur, 2)}
    react_prev = None
    for fi in range(nfr):
        t = fi / FPS
        frame = fundo.copy()
        if t < t_pausa:
            s = next(x for x in segs if x["o"] <= t + 1e-6 < x["o"] + x["n"] / FPS + 1e-6)
            ts = s["a"] + (t - s["o"])
            fr = pega(int(round(ts * FPS)))
            z = zoom_em(t, eventos)
            top_np = topo(fr, ts, z, trk, cfg)
            congelado = top_np
            frame.paste(Image.fromarray(top_np).convert("RGBA"), (0, 0))
        else:
            if t < t_fala:
                tim = Image.fromarray((congelado * 0.85).astype(np.uint8)).convert("RGBA")
            else:
                if not isinstance(congelado, Image.Image):
                    congelado = Image.fromarray((congelado * 0.85).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6))
                tim = congelado.convert("RGBA")
            frame.paste(tim, (0, 0))
        # react (embaixo) até a pausa (+150ms de fade)
        if t < t_pausa + 0.15:
            i = next((k for k, r in enumerate(reacts) if t < r["ate"]), len(reacts) - 1)
            r = reacts[i]
            t_ini = reacts[i - 1]["ate"] if i > 0 else 0
            dt = t - t_ini
            idle = 1 + 0.01 * (1 - math.cos(2 * math.pi * t / 2.4))
            pop = 1.06 - 0.06 * v4.ease_out_cubic(dt / 0.16) if i > 0 else 1.0
            bob = 8 * math.sin(2 * math.pi * t / 2.4)
            a = 1.0 if t < t_pausa else max(0, 1 - (t - t_pausa) / 0.15)
            im = v4.escala(r["im"], idle * pop)
            x, y = 540 - im.width / 2, 1890 - im.height + 10 + bob
            if i > 0 and dt < 0.12:  # crossfade 120ms
                prev = v4.escala(reacts[i - 1]["im"], idle)
                v4.cola(frame, prev, 540 - prev.width / 2, 1890 - prev.height + 10 + bob, "esq-topo", a * (1 - dt / 0.12))
                a *= dt / 0.12
            v4.cola(frame, im, x, y, "esq-topo", a)
        # Vitinho final: sobe de baixo pro centro
        if t >= t_fala:
            dt = t - t_fala
            p = v4.ease_out_back(dt / 0.45, 1.6)
            idle = 1 + 0.01 * (1 - math.cos(2 * math.pi * dt / 2.4))
            bob = 8 * math.sin(2 * math.pi * dt / 2.4)
            im = v4.escala(vit, idle)
            yf = 1890 - im.height + 10
            y = yf + (1 - p) * 900 + bob
            v4.cola(frame, im, 540 - im.width / 2, y, "esq-topo", min(1, dt / 0.12))
        # números falados
        for n in numeros:
            if t < t_pausa:
                a, s = v4.envelope(t, n["t0"], n["t1"])
                if a > 0:
                    v4.cola(frame, v4.escala(n["im"], s), 900, 330, "centro", a)
        # headline
        if t < hl["t1"]:
            a = min(1, (hl["t1"] - t) / 0.2)
            v4.cola(frame, hl_im, 540, 118, "topo", a)
        # legenda
        if t < t_pausa:
            for g in grupos:
                if g["t0"] <= t < g["t1"]:
                    v4.cola(frame, v4.legenda_sprite(g, t, chaves), 540, 1040)
                    break
        elif t_fala <= t < t_perg:
            for g in grupos_f:
                if g["t0"] <= t < g["t1"]:
                    v4.cola(frame, v4.legenda_sprite(g, t, chaves_f), 540, 560)
                    break
        if t >= t_perg:
            a, s = v4.envelope(t, t_perg, dur + 1)
            v4.cola(frame, v4.escala(perg_im, s), 540, 560, "centro", a)
        v4.cola(frame, marca, 64, 1508, "esq-topo")
        v4.cola(frame, cred, 64, 1556, "esq-topo")
        pr.stdin.write(frame.convert("RGB").tobytes())
    pr.stdin.close()
    if pr.wait() != 0:
        raise RuntimeError("ffmpeg falhou")
    os.replace(out + ".part.mp4", out)
    log["grupos_legenda"] = len(grupos) + len(grupos_f)
    log["chunk_min_fala_final"] = round(min(g["t1"] - g["t0"] for g in grupos_f), 2)
    json.dump(log, open(f"{tmp}/log.json", "w"), indent=1)
    return out, log


if __name__ == "__main__":
    wd = sys.argv[1]
    cfg = json.load(open(sys.argv[2]))
    o, lg = render(wd, cfg)
    print(o)
    print(json.dumps(lg, ensure_ascii=False))
