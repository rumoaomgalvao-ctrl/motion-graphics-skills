#!/usr/bin/env python3
"""Corte SPEC v8 (pack 2026-12-19 em diante): crop TRAVADO da fonte em cima (1080x1114, sem face-track,
o crop já exclui logo/tarja), react alpha estático embaixo (troca só em virada semântica, crossfade 100 ms,
transform idêntico), headline 0-3.2 s, legenda y1040 (hard cut), freeze 0.25-0.40 s, fala final do Vitinho
(chroma verde -> key) na metade inferior, pergunta binária sobre os últimos 0.9 s, áudio loudnorm -14.

Uso: render_v8.py <workdir> <corte.json> [--so-plano]

corte.json (modelo em exemplos/corte_v8_2026_12_19.json):
 id, bruto, palavras (STT da fonte), crop [w,h,x,y], trecho [a,b], pausa_max, pausa_alvo, nao_comprimir [[a,b]],
 freeze_insert {"de":22.40,"ate":25.40,"pico":1.05} (insert de terceiro: congela+zoom, áudio contínuo),
 excisao [{"de":22.46,"ate":25.49,"xf":0.02}] (remove o trecho de vez; emenda em fronteira de frase com crossfade),
 correcoes {"palavra errada": "certa"}, sem_legenda [[a,b]] (STT incerto na fonte, em s da fonte),
 headline {linhas,destaque}, chaves, punch [{w,pico}], reacts [{img, w|t}], voz {video,palavras,texto,
 gap_max,gap_alvo}, pergunta {linhas,destaque}, credito, freeze_s.
Saída: finais/<id>_final.mp4 (+ tmp_<id>/log.json com a linha do tempo para o qa_v8.py). Nunca sobrescreve:
se o final existir, grava com sufixo _rN.
"""
import difflib, json, math, os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import cv2  # noqa: E402
from PIL import Image  # noqa: E402
import v4  # noqa: E402

W, H, FPS = 1080, 1920, 30
TOP_H = 1114
BG = (11, 18, 32)


# ---------- áudio: máscara de voz ----------
def pcm(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def db_janelas(a, win=0.02):
    n = int(16000 * win)
    k = len(a) // n
    return 20 * np.log10(np.sqrt((a[:k * n].reshape(k, n) ** 2).mean(1)) + 1e-9)


def corridas_silencio(db, win=0.02, folga=28):
    """[(t0,t1)] de janelas abaixo de (p90 - folga) dB"""
    thr = np.percentile(db, 90) - folga
    mudo = db < thr
    out, i = [], 0
    while i < len(mudo):
        if mudo[i]:
            j = i
            while j < len(mudo) and mudo[j]:
                j += 1
            out.append((i * win, j * win))
            i = j
        else:
            i += 1
    return out, thr


# ---------- linha do tempo da fonte ----------
def monta_fonte(cfg, workdir):
    a0, b0 = cfg["trecho"]
    sil, thr = corridas_silencio(db_janelas(pcm(f"{workdir}/{cfg['bruto']}")))
    pmax, palvo = cfg.get("pausa_max", 0.30), cfg.get("pausa_alvo", 0.16)
    protegido = cfg.get("nao_comprimir", [])
    cortes = []
    if cfg.get("comprimir", True):
        for s0, s1 in sil:
            if s1 - s0 <= pmax or s0 < a0 or s1 > b0:
                continue
            if any(not (s1 <= p0 or s0 >= p1) for p0, p1 in protegido):
                continue
            cortes.append((s0 + palvo / 2, s1 - palvo / 2))
    keep, cur = [], a0
    for c0, c1 in cortes:
        keep.append([cur, c0, None])
        cur = c1
    keep.append([cur, b0, None])
    # excisão (v2 do C04, 12-19): remove de vez trechos da fonte [de, ate] (ex.: insert de terceiro); o segmento
    # seguinte entra com crossfade de áudio curto ("xf" s) na emenda, sem mudar a duração nem o sincronismo
    for ex in cfg.get("excisao", []):
        novo = []
        for a, b, x in keep:
            if b <= ex["de"] or a >= ex["ate"]:
                novo.append([a, b, x])
                continue
            if a < ex["de"]:
                novo.append([a, ex["de"], x])
            if b > ex["ate"]:
                novo.append([ex["ate"], b, ex.get("xf", 0.02)])
        keep = novo
    fz = cfg.get("freeze_insert")
    segs = []
    for a, b, xf in keep:
        if fz and a < fz["ate"] and b > fz["de"]:  # divide em antes / freeze / depois
            if fz["de"] > a:
                segs.append({"a": a, "b": fz["de"], "freeze": None})
            segs.append({"a": fz["de"], "b": fz["ate"], "freeze": fz["de"], "pico": fz.get("pico", 1.05)})
            if b > fz["ate"]:
                segs.append({"a": fz["ate"], "b": b, "freeze": None})
        else:
            segs.append({"a": a, "b": b, "freeze": None, "xf": xf})
    t = 0.0
    for s in segs:
        n = max(1, round((s["b"] - s["a"]) * FPS))
        s["n"], s["o"] = n, t
        s["b"] = s["a"] + n / FPS
        t += n / FPS
    return segs, t, thr


def src2out(segs, ts, borda=0.06):
    for s in segs:
        if s["a"] - borda <= ts <= s["b"] + borda:
            return s["o"] + min(max(ts - s["a"], 0), s["n"] / FPS)
    return None


def remapeia(words, segs):
    out = []
    for w in words:
        a, b = src2out(segs, w["start"]), src2out(segs, w["end"])
        if a is None and b is not None:
            # palavra cujo início (STT, que adianta 0.05-0.15 s) cai na excisão mas o fim está no segmento seguinte:
            # o som está depois da emenda -> começa no início do segmento (ex.: "Outro" após o insert do C04)
            s0 = next((s for s in segs if s["a"] - 0.06 <= w["end"] <= s["b"] + 0.06), None)
            if s0 is not None and s0["a"] - w["start"] < 0.25:
                a = s0["o"]
        if a is None or b is None:
            continue
        out.append({**w, "start": a, "end": max(b, a + 0.05), "src": w["start"]})
    return out


# ---------- fala final (Vitinho) ----------
def monta_voz(cfg, workdir, tmp):
    """corta o silêncio de entrada, comprime pausas > gap_max (só em fronteira de frase), cauda <= 0.35 s;
    devolve (mp4 720x1280 30fps, lista de segmentos [(a,b,o)], duração, t_primeira_palavra, t_ultima_palavra)"""
    v = cfg["voz"]
    src = f"{workdir}/{v['video']}"
    a = pcm(src)
    db = db_janelas(a)
    sil, thr = corridas_silencio(db, folga=30)
    dur = len(a) / 16000
    fala = np.where(db > thr)[0]
    s0, s1 = fala[0] * 0.02, (fala[-1] + 1) * 0.02
    lead, tail = v.get("lead", 0.04), v.get("tail", 0.35)
    gmax, galvo = v.get("gap_max", 0.50), v.get("gap_alvo", 0.34)
    keep, cur = [], max(0, s0 - lead)
    for g0, g1 in sil:
        if g0 > s0 and g1 < s1 and g1 - g0 > gmax:
            keep.append([cur, g0 + galvo / 2])
            cur = g1 - galvo / 2
    keep.append([cur, min(dur, s1 + tail)])
    segs, t = [], 0.0
    for x0, x1 in keep:
        n = max(1, round((x1 - x0) * FPS))
        segs.append({"a": x0, "b": x0 + n / FPS, "o": t, "n": n})
        t += n / FPS
    fc, lv, la = [], [], []
    for i, s in enumerate(segs):
        fc.append(f"[0:v]trim={s['a']:.4f}:{s['b']:.4f},setpts=PTS-STARTPTS,fps={FPS}[v{i}]")
        fc.append(f"[0:a]atrim={s['a']:.4f}:{s['b']:.4f},asetpts=PTS-STARTPTS,"
                  f"afade=t=in:d=0.006,afade=t=out:st={max(0, s['n'] / FPS - 0.01):.4f}:d=0.01[a{i}]")
        lv.append(f"[v{i}]")
        la.append(f"[a{i}]")
    fc.append("".join(x for p in zip(lv, la) for x in p) + f"concat=n={len(segs)}:v=1:a=1[v][a]")
    out = f"{tmp}/voz_trim.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]",
                    "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
                    out], check=True)
    # tempos (no clip aparado) do 1º/último som
    def mapa(ts):
        for s in segs:
            if s["a"] - 1e-3 <= ts <= s["b"] + 1e-3:
                return s["o"] + ts - s["a"]
        return None
    return out, segs, t, mapa(s0), mapa(s1), mapa


def alinha_script(script, det):
    """tempo por palavra do texto exato do roteiro, a partir das palavras detectadas (difflib; sobras interpoladas)"""
    toks = script.split()
    ns = [v4.norm(t) for t in toks]
    nd = [v4.norm(w["text"]) for w in det]
    sm = difflib.SequenceMatcher(None, ns, nd, autojunk=False)
    tempos = [None] * len(toks)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            for k in range(i2 - i1):
                tempos[i1 + k] = (det[j1 + k]["start"], det[j1 + k]["end"])
        elif op == "replace":
            t0, t1 = det[j1]["start"], det[j2 - 1]["end"]
            pesos = [len(ns[i]) + 1 for i in range(i1, i2)]
            c = t0
            for i, p in zip(range(i1, i2), pesos):
                d = (t1 - t0) * p / sum(pesos)
                tempos[i] = (c, c + d)
                c += d
    # delete: interpola entre vizinhos
    for i, t in enumerate(tempos):
        if t is None:
            prev = next((tempos[k][1] for k in range(i - 1, -1, -1) if tempos[k]), det[0]["start"])
            nxt = next((tempos[k][0] for k in range(i + 1, len(tempos)) if tempos[k]), det[-1]["end"])
            meio = (prev + nxt) / 2
            tempos[i] = (meio - 0.06, meio + 0.06) if nxt - prev < 0.3 else (prev, min(prev + 0.18, nxt))
    return [{"text": tk, "start": a, "end": b} for tk, (a, b) in zip(toks, tempos)]


def refina_tempos(txt_words, tempo_words, vies=0.08):
    """texto do modelo grande + tempos do modelo pequeno (os onsets do small bateram com os vales de energia do áudio,
    o medium chegou 0.05-0.15 s atrasado). Palavra sem par fica com o tempo do medium - vies."""
    a = [v4.norm(w["text"]) for w in txt_words]
    b = [v4.norm(w["text"]) for w in tempo_words]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    out = [{**w, "start": max(0.0, w["start"] - vies), "end": max(0.0, w["end"] - vies)} for w in txt_words]
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            for k in range(i2 - i1):
                out[i1 + k]["start"] = tempo_words[j1 + k]["start"]
                out[i1 + k]["end"] = max(tempo_words[j1 + k]["end"], tempo_words[j1 + k]["start"] + 0.06)
    return out


# ---------- legenda ----------
def chunks(palavras, t0, t1, chaves, maxw=3, gap=0.35, maxpx=900, cauda=0.10):
    f = v4.fonte(72)
    ch = {v4.norm(c) for c in chaves}
    grupos, cur = [], []
    for w in palavras:
        if not (t0 - 0.01 <= w["start"] < t1):
            continue
        txt = re.sub(r"[,.;:…]+$", "", w["text"].upper().strip())
        it = {"txt": txt, "start": w["start"], "end": w["end"], "imp": False}
        fecha = cur and (len(cur) >= maxw or w["start"] - cur[-1]["end"] > gap or cur[-1].get("brk")
                         or v4.largura(" ".join(c["txt"] for c in cur + [it]), f) > maxpx)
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
        a, b = g[0]["start"], min(g[-1]["end"] + cauda, t1)
        if i + 1 < len(grupos):
            b = min(b, grupos[i + 1][0]["start"])
        out.append({"t0": a, "t1": max(b, a + 0.12), "words": g, "imp": False})
    return out, ch


# ---------- react ----------
JANELA_Y0, JANELA_H = 110, 640  # janela fixa nas imagens 458x1088: igual em todas as expressões


def react_sprite(path):
    im = np.array(Image.open(path).convert("RGBA")).astype(np.int32)
    a = im[:, :, 3]
    n, lab, st, _ = cv2.connectedComponentsWithStats((a > 100).astype(np.uint8), 8)
    if n > 1:  # tira o braço vizinho que vaza na borda
        big = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
        a = a * cv2.dilate((lab == big).astype(np.uint8), np.ones((5, 5), np.uint8))
    r, g, b = im[:, :, 0], im[:, :, 1], im[:, :, 2]
    g = np.minimum(g, np.maximum(r, b))  # despill do verde
    a = np.where(a < 40, 0, a)
    a = cv2.erode(a.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.int32)
    out = np.dstack([r, g, b, a]).clip(0, 255).astype(np.uint8)[JANELA_Y0:JANELA_Y0 + JANELA_H]
    s = 700 / JANELA_H
    pil = Image.fromarray(out, "RGBA").resize((int(out.shape[1] * s), 700), Image.LANCZOS)
    al = np.array(pil.getchannel("A")).astype(np.float32)
    fade = np.clip((np.arange(700)[:, None] - 640) / 60.0, 0, 1)  # esmaece os últimos 60 px (corte do tronco)
    pil.putalpha(Image.fromarray((al * (1 - fade)).astype(np.uint8)))
    return pil


# ---------- vídeo ----------
def leitor_crop(path, crop, fps=FPS):
    cw, ch, cx, cy = crop
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-vf", f"fps={fps},format=rgb24,crop={cw}:{ch}:{cx}:{cy}", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    idx, fr = -1, None

    def pega(i):
        nonlocal idx, fr
        while idx < i:
            buf = p.stdout.read(cw * ch * 3)
            if len(buf) < cw * ch * 3:
                return fr
            fr = np.frombuffer(buf, np.uint8).reshape(ch, cw, 3)
            idx += 1
        return fr
    return pega


def leitor_voz(path):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-vf", f"fps={FPS}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         stdout=subprocess.PIPE)

    def prox():
        buf = p.stdout.read(720 * 1280 * 3)
        if len(buf) < 720 * 1280 * 3:
            return None
        return np.frombuffer(buf, np.uint8).reshape(1280, 720, 3)
    return prox


VZ_SCALE, VZ_Y0, VZ_H = 1.3, 10, 620  # janela do Vitinho: cabeça+pescoço, escala 1.3 -> 936x806 na metade inferior


def key_vitinho(fr):
    """chroma verde -> RGBA 936x806 (alpha por g-max(r,b), despill, 1 px de erosão)"""
    x = fr[VZ_Y0:VZ_Y0 + VZ_H].astype(np.int32)
    r, g, b = x[..., 0], x[..., 1], x[..., 2]
    gs = g - np.maximum(r, b)
    al = np.clip(1 - (gs - 22) / 28.0, 0, 1)
    al = cv2.erode((al * 255).astype(np.uint8), np.ones((3, 3), np.uint8))
    g = np.minimum(g, np.maximum(r, b))
    rgba = np.dstack([r, g, b, al]).clip(0, 255).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA").resize((int(720 * VZ_SCALE), int(VZ_H * VZ_SCALE)), Image.LANCZOS)


def topo(fr, z):
    ch, cw = fr.shape[:2]
    wc, hc = cw / z, ch / z
    x0, y0 = (cw - wc) / 2, (ch - hc) / 2
    sx, sy = W / wc, TOP_H / hc
    M = np.float32([[sx, 0, -x0 * sx], [0, sy, -y0 * sy]])
    return cv2.warpAffine(fr, M, (W, TOP_H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)


def zoom_em(t, eventos):
    z = 1.0
    for e in eventos:
        d = t - e["t"]
        if d < 0:
            continue
        sub, hold, desce = 0.22, e.get("hold", 0.70), 0.28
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


# ---------- áudio ----------
def lufs(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    s = r[r.rfind("Summary:"):]
    return float(re.search(r"I:\s+(-?[\d.]+) LUFS", s).group(1))


def audio(cfg, workdir, segs, t_src, voz_mp4, t_fala, dur, tmp):
    src = f"{workdir}/{cfg['bruto']}"
    parts = []
    for i, s in enumerate(segs):
        d = s["n"] / FPS
        nxt = segs[i + 1].get("xf") if i + 1 < len(segs) else None
        ext = nxt or 0.0  # prolonga o áudio do segmento anterior pelo crossfade da emenda: duração total preservada
        fin = "" if nxt else f",afade=t=out:st={max(0, d - 0.012):.4f}:d=0.012"
        ini = "" if s.get("xf") else ",afade=t=in:d=0.008"
        parts.append(f"[0:a]atrim={s['a']:.4f}:{s['a'] + d + ext:.4f},asetpts=N/SR/TB{ini}{fin}[a{i}]")
    cur = "[a0]"
    for i in range(1, len(segs)):
        o = f"[j{i}]"
        if segs[i].get("xf"):
            parts.append(f"{cur}[a{i}]acrossfade=d={segs[i]['xf']:.3f}:c1=tri:c2=tri{o}")
        else:
            parts.append(f"{cur}[a{i}]concat=n=2:v=0:a=1{o}")
        cur = o
    cadeia = "highpass=f=70,acompressor=threshold=-18dB:ratio=3:attack=10:release=120:makeup=2"
    fc = ";".join(parts) + f";{cur}{cadeia}[v]"
    fonte = f"{tmp}/fonte.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-filter_complex", fc, "-map", "[v]", "-ar", "48000", "-ac", "2", fonte],
                   check=True)
    voz = f"{tmp}/voz.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", voz_mp4, "-vn", "-af", "highpass=f=70", "-ar", "48000", "-ac", "2", voz],
                   check=True)
    lf, lv = lufs(fonte), lufs(voz)
    alvo_f = -14.5
    gf, gv = alvo_f - lf, alvo_f + 1.0 - lv  # Vitinho +1 dB sobre a fonte
    ms = int(round(t_fala * 1000))
    mix = f"{tmp}/mix.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", fonte, "-i", voz, "-filter_complex",
                    f"[0:a]volume={gf:.2f}dB,alimiter=limit=0.89:level=disabled[f];"
                    f"[1:a]volume={gv:.2f}dB,alimiter=limit=0.89:level=disabled,adelay={ms}|{ms}[v];"
                    f"[f][v]amix=inputs=2:normalize=0:duration=longest,apad=whole_dur={dur:.3f}[m]", "-map", "[m]",
                    "-t", f"{dur:.3f}", "-ar", "48000", mix], check=True)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", mix, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    js = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
    ln = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:"
          f"measured_LRA={js['input_lra']}:measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true")
    final = f"{tmp}/audio.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mix, "-af", f"{ln},alimiter=limit=0.84:level=disabled,aresample=48000",
                    "-t", f"{dur:.3f}", "-ar", "48000", final], check=True)
    return final, {"lufs_fonte_antes": round(lf, 1), "lufs_voz_antes": round(lv, 1), "ganho_fonte_db": round(gf, 1),
                   "ganho_voz_db": round(gv, 1)}


def refina_chunks(grupos, sil, min_sil=0.18, cauda=0.10):
    """usa a máscara de voz do áudio final: quebra chunk que atravessa silêncio > min_sil, empurra início que cai em
    silêncio e limita o fim a (início do silêncio + cauda). Evita legenda parada sobre pausa (>0.25 s reprova)."""
    sil = [(a, b) for a, b in sil if b - a >= min_sil]
    out = []
    for g in grupos:
        ws = list(g["words"])
        t0 = g["t0"]
        while ws:
            cut = None
            for a, b in sil:
                if b <= t0 + 0.02:
                    continue
                if a <= t0 + 0.02 < b:  # início em silêncio: espera a voz voltar
                    t0 = b
                    ws = [w for w in ws if w["end"] > t0]
                    cut = "reinicia"
                    break
                if t0 < a < g["t1"] and any(w["start"] >= a for w in ws) and any(w["start"] < a for w in ws):
                    cut = a
                    break
            if cut == "reinicia":
                if not ws:
                    break
                continue
            if cut is None:
                out.append({**g, "t0": t0, "words": ws, "t1": g["t1"]})
                ws = []
            else:
                antes = [w for w in ws if w["start"] < cut]
                depois = [w for w in ws if w["start"] >= cut]
                out.append({**g, "t0": t0, "words": antes, "t1": min(g["t1"], cut + cauda)})
                ws = depois
                t0 = ws[0]["start"]
                for a, b in sil:
                    if a <= t0 < b:
                        t0 = b
    for gg in out:  # fim: não passa do início do 1º silêncio longo dentro do chunk
        for a, b in sil:
            if gg["t0"] < a < gg["t1"]:
                gg["t1"] = max(gg["t0"] + 0.12, a + cauda)
                break
    return out


def fit(sprite, maxw=920):
    if sprite.width > maxw:
        s = maxw / sprite.width
        return sprite.resize((maxw, int(sprite.height * s)), Image.LANCZOS)
    return sprite


def render(workdir, cfg):
    tmp = f"{workdir}/tmp_{cfg['id']}"
    os.makedirs(tmp, exist_ok=True)
    os.makedirs(f"{workdir}/finais", exist_ok=True)
    out = f"{workdir}/finais/{cfg['id']}_final.mp4"
    k = 1
    while os.path.exists(out):  # nunca sobrescreve
        k += 1
        out = f"{workdir}/finais/{cfg['id']}_final_r{k}.mp4"
    words = json.load(open(f"{workdir}/{cfg['palavras']}"))["words"]
    if cfg.get("palavras_tempo"):
        words = refina_tempos(words, json.load(open(f"{workdir}/{cfg['palavras_tempo']}"))["words"])
    for w in words:
        for a, b in cfg.get("correcoes", {}).items():
            w["text"] = re.sub(re.escape(a), b, w["text"], flags=re.I)
    segs, t_src, thr_fonte = monta_fonte(cfg, workdir)
    ow = remapeia(words, segs)
    # janelas sem legenda (STT incerto): em tempo da fonte
    for a, b in cfg.get("sem_legenda", []):
        ow = [w for w in ow if not (a - 0.02 <= w["src"] <= b)]
    # fim real da fala da fonte -> cauda curta antes do freeze
    freeze_s = cfg.get("freeze_s", 0.26)
    voz_mp4, vsegs, vdur, v_s0, v_s1, vmapa = monta_voz(cfg, workdir, tmp)
    v = cfg["voz"]
    det = json.load(open(f"{workdir}/{v['palavras']}"))["words"]
    if v.get("palavras_tempo"):
        det = refina_tempos(det, json.load(open(f"{workdir}/{v['palavras_tempo']}"))["words"])
    vw = alinha_script(v["texto"], det)
    vw = [{"text": w["text"], "start": vmapa(w["start"]) if vmapa(w["start"]) is not None else 0,
           "end": vmapa(w["end"]) if vmapa(w["end"]) is not None else vdur} for w in vw]
    t_pausa = t_src
    t_fala = t_src + freeze_s
    t_end = t_fala + vdur
    vw = [{**w, "start": w["start"] + t_fala, "end": w["end"] + t_fala} for w in vw]
    # pergunta final: últimos 0.9 s (a cauda de silêncio fica <= 0.40)
    perg_dur = cfg.get("pergunta_dur", 0.90)
    t_perg = t_end - perg_dur

    eventos = []
    for p in cfg.get("punch", []):
        eventos.append({"t": resolve(p["w"], ow), "pico": p["pico"], "hold": p.get("hold", 0.70), "w": p["w"]})
    for s in segs:
        if s["freeze"] is not None:  # insert de terceiro: freeze + zoom 1.00 -> pico durante todo o freeze
            eventos.append({"t": s["o"], "pico": s["pico"], "hold": s["n"] / FPS - 0.50, "w": "freeze_insert"})
    assert len(eventos) <= 2, "máx 2 zoom punches"
    reacts = [{"im": react_sprite(f"{workdir}/{r['img']}"), "nome": os.path.basename(r["img"]),
               "t": 0.0 if i == 0 else resolve(r["w"], ow), "gatilho": r.get("w", "gancho")} for i, r in enumerate(cfg["reacts"])]
    assert len(reacts) - 1 <= 4, "máx 4 trocas de react"

    grupos, ch = chunks(ow, 0, t_src, cfg.get("chaves", []))
    if grupos and grupos[0]["t0"] <= 0.5 and not cfg.get("sem_legenda"):
        grupos[0]["t0"] = 0.0
    grupos_f, ch_f = chunks(vw, t_fala, t_end, cfg.get("chaves_final", []))

    hl = cfg["headline"]
    hl_im = fit(v4.texto(hl["linhas"], 76, 900, fill="creme", stroke=12, destaque=hl.get("destaque"), lh=95))
    perg = cfg["pergunta"]
    perg_im = fit(v4.texto(perg["linhas"], 96, 900, fill="creme", stroke=14, destaque=perg.get("destaque"), cor_destaque="dourado", lh=122))
    marca = v4.marca()
    cred = v4.texto([cfg["credito"]], 32, 800, fill="marca", stroke=6, sombra=None, align="left")
    marca2 = v4.texto(["@conquiste.", "independencia"], 30, 800, fill="marca", stroke=6, sombra=None, align="left", lh=38)
    cred2 = v4.texto(cfg["credito_2l"], 28, 800, fill="marca", stroke=6, sombra=None, align="left", lh=36)

    aud, alog = audio(cfg, workdir, segs, t_src, voz_mp4, t_fala, t_end, tmp)
    sil_f, _ = corridas_silencio(db_janelas(pcm(aud)), folga=30)
    grupos = refina_chunks(grupos, sil_f)
    grupos_f = refina_chunks(grupos_f, sil_f)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-framerate", str(FPS), "-i", "-",
           "-i", aud, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-profile:v", "high", "-level", "4.1", "-pix_fmt", "yuv420p",
           "-crf", "18", "-preset", "medium", "-maxrate", "12M", "-bufsize", "24M", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
           "-ac", "2", "-t", f"{t_end:.3f}", "-movflags", "+faststart", out + ".part.mp4"]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    pega = leitor_crop(f"{workdir}/{cfg['bruto']}", cfg["crop"])
    prox_voz = leitor_voz(voz_mp4)
    nfr = int(math.ceil(t_end * FPS - 1e-6))
    fundo = Image.new("RGBA", (W, H), BG + (255,))
    ultimo, congelado = None, None
    for fi in range(nfr):
        t = fi / FPS
        frame = fundo.copy()
        if t < t_pausa - 1e-6:
            s = next(x for x in segs if x["o"] - 1e-6 <= t < x["o"] + x["n"] / FPS - 1e-6)
            if s["freeze"] is not None:
                if congelado is None:
                    congelado = pega(int(round(s["freeze"] * FPS))).copy()
                fr = congelado
            else:
                congelado = None
                ts = s["a"] + (t - s["o"])
                fr = pega(int(round(ts * FPS)))
            top = topo(fr, zoom_em(t, eventos))
            ultimo = top
            frame.paste(Image.fromarray(top).convert("RGBA"), (0, 0))
        else:
            esc = 0.85  # escurece 15% no freeze e atrás da fala
            frame.paste(Image.fromarray((ultimo * esc).astype(np.uint8)).convert("RGBA"), (0, 0))
        # react (parte de baixo): estático, crossfade 100 ms entre expressões, sai quando o Vitinho entra
        if t < t_fala + 0.1:
            i = max(k for k, r in enumerate(reacts) if t >= r["t"] - 1e-6)
            a_out = 1.0 if t < t_fala else max(0.0, 1 - (t - t_fala) / 0.1)
            dt = t - reacts[i]["t"]
            if i > 0 and dt < 0.10:
                v4.cola(frame, reacts[i - 1]["im"], 540, 1160, "topo", a_out * (1 - dt / 0.10))
                v4.cola(frame, reacts[i]["im"], 540, 1160, "topo", a_out * dt / 0.10)
            else:
                v4.cola(frame, reacts[i]["im"], 540, 1160, "topo", a_out)
        vit = False
        if t >= t_fala - 1e-6:
            fv = prox_voz()
            if fv is not None:
                spr = key_vitinho(fv)
                v4.cola(frame, spr, 72, TOP_H, "esq-topo")
                vit = True
        if t < 3.2:
            v4.cola(frame, hl_im, 540, 100, "topo", min(1, (3.2 - t) / 0.2))
        # legenda (hard cut)
        lista = grupos if t < t_pausa else grupos_f
        for g in lista:
            if g["t0"] <= t < g["t1"]:
                v4.cola(frame, v4.legenda_sprite(g, t, ch if t < t_pausa else ch_f, pop=False), 540, 1040)
                break
        if t >= t_perg:
            a, sc = v4.envelope(t, t_perg, t_end + 1, entra=0.15)
            v4.cola(frame, v4.escala(perg_im, sc), 540, 560, "centro", a)
        if vit:
            v4.cola(frame, marca2, 64, 1500, "esq-topo")
            v4.cola(frame, cred2, 64, 1584, "esq-topo")
        else:
            v4.cola(frame, marca, 64, 1508, "esq-topo")
            v4.cola(frame, cred, 64, 1556, "esq-topo")
        pr.stdin.write(frame.convert("RGB").tobytes())
    pr.stdin.close()
    if pr.wait() != 0:
        raise RuntimeError("ffmpeg falhou")
    os.replace(out + ".part.mp4", out)
    log = {"id": cfg["id"], "arquivo": out, "duracao": round(t_end, 2), "fonte": [0, round(t_src, 2)], "freeze": [round(t_pausa, 2), round(t_fala, 2)],
           "fala_final": [round(t_fala, 2), round(t_end, 2)], "pergunta": [round(t_perg, 2), round(t_end, 2)],
           "segmentos_fonte": [{"fonte": [round(s["a"], 2), round(s["b"], 2)], "saida": [round(s["o"], 2), round(s["o"] + s["n"] / FPS, 2)],
                                "freeze_insert": s["freeze"], "crossfade_in": s.get("xf")} for s in segs],
           "excisao_fonte": cfg.get("excisao", []),
           "voz_segmentos_clip": [[round(s["a"], 2), round(s["b"], 2)] for s in vsegs],
           "reacts": [{"t": round(r["t"], 2), "img": r["nome"], "gatilho": r["gatilho"]} for r in reacts],
           "punches": [{"t": round(e["t"], 2), "pico": e["pico"], "gatilho": e["w"]} for e in eventos],
           "legendas": [{"t0": round(g["t0"], 2), "t1": round(g["t1"], 2), "txt": " ".join(w["txt"] for w in g["words"]), "fase": "fonte"} for g in grupos]
           + [{"t0": round(g["t0"], 2), "t1": round(g["t1"], 2), "txt": " ".join(w["txt"] for w in g["words"]), "fase": "vitinho"} for g in grupos_f],
           "audio": alog, "limiar_silencio_fonte_db": round(float(thr_fonte), 1), "sem_legenda_fonte": cfg.get("sem_legenda", [])}
    json.dump(log, open(f"{tmp}/log.json", "w"), indent=1, ensure_ascii=False)
    return out, log


if __name__ == "__main__":
    wd = sys.argv[1]
    cfg = json.load(open(sys.argv[2]))
    o, lg = render(wd, cfg)
    print(o)
    print(json.dumps({k: lg[k] for k in ("duracao", "fonte", "freeze", "fala_final", "pergunta", "reacts", "punches", "audio")}, ensure_ascii=False))
