#!/usr/bin/env python3
"""Etapa 1 — monta a base de cada reel: corta as cenas (in/out do spec), escala
para 1080x1920 @30fps, junta, normaliza loudness em duas passadas (-14 LUFS,
TP -1.5) e grava a linha do tempo de palavras (STT remapeado) em JSON.

Uso: base.py <workdir> <spec.json> [reel_id ...]
workdir precisa ter cenas/<arquivo>.mp4 e stt/<arquivo-sem-ext>.json
(formato ElevenLabs scribe: words[] com text/start/end/type).
"""
import json, os, re, subprocess, sys, unicodedata

W, H, FPS = 1080, 1920, 30


def norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9%]", "", s)


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"falhou: {' '.join(cmd[:6])}...\n{r.stderr[-2000:]}")
    return r


def scene_gain(path, t_in, t_out, alvo, gmax, pre=""):
    """ganho (dB) para levar o trecho da cena a `alvo` LUFS, limitado a +-gmax.
    `pre`: filtro aplicado antes da medição (o mesmo que entra na montagem)."""
    r = subprocess.run(["ffmpeg", "-v", "info", "-ss", str(t_in), "-to", str(t_out), "-i", path, "-af",
                        (pre + "," if pre else "") + "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r)
    if not m or float(m[-1]) < -60:
        return 0.0, None
    I = float(m[-1])
    return max(-gmax, min(gmax, alvo - I)), I


def build(workdir, reel):
    segs = reel["cenas"]
    niv = reel.get("nivelar_cenas")  # ex.: {"alvo": -16, "ganho_max": 9}
    reel["_niveis"] = []
    rid = reel["id"]
    os.makedirs(f"{workdir}/base", exist_ok=True)
    inputs, fv, fa = [], [], []
    for i, s in enumerate(segs):
        inputs += ["-i", f"{workdir}/cenas/{s['arquivo']}"]
        dur = s["out"] - s["in"]
        fv.append(
            f"[{i}:v]trim={s['in']}:{s['out']},setpts=PTS-STARTPTS,"
            f"scale={W}:{H}:flags=lanczos,fps={FPS},setsar=1[v{i}]"
        )
        g = 0.0
        if niv:
            g, I = scene_gain(f"{workdir}/cenas/{s['arquivo']}", s["in"], s["out"], s.get("alvo", niv["alvo"]),
                              s.get("ganho_max", niv.get("ganho_max", 9)), s.get("af", ""))
            reel["_niveis"].append({"cena": s["arquivo"], "lufs_antes": I, "ganho_db": round(g, 1)})
        fa.append(
            f"[{i}:a]atrim={s['in']}:{s['out']},asetpts=PTS-STARTPTS,{s['af'] + ',' if s.get('af') else ''}volume={g:.2f}dB,"
            f"aresample=48000,afade=t=in:d=0.015,afade=t=out:st={dur-0.02:.3f}:d=0.02[a{i}]"
        )
    cat = "".join(f"[v{i}][a{i}]" for i in range(len(segs)))
    fc = ";".join(fv + fa) + f";{cat}concat=n={len(segs)}:v=1:a=1[v][a]"
    raw = f"{workdir}/base/{rid}_raw.mp4"
    run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
         "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-c:a", "pcm_s16le", "-f", "mov", raw])
    # loudnorm 2 passadas
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", raw, "-af",
                        "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
    af = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:"
          f"linear=true,aresample=48000")
    out = f"{workdir}/base/{rid}.mp4"
    run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-c:v", "copy", "-af", af, "-c:a", "aac", "-b:a", "192k",
         "-f", "mov", out])
    os.remove(raw)
    # palavras no tempo de saída
    words, off = [], 0.0
    for s in segs:
        stt = json.load(open(f"{workdir}/stt/{s['arquivo'][:-4]}.json"))
        for w in stt["words"]:
            if w["type"] != "word":
                continue
            if w["start"] >= s["in"] - 0.05 and w["end"] <= s["out"] + 0.15:
                words.append({"text": w["text"], "start": round(off + max(0, w["start"] - s["in"]), 3),
                              "end": round(off + min(s["out"], w["end"]) - s["in"], 3),
                              "cena": s["arquivo"]})
            elif w["start"] < s["out"] and w["end"] > s["in"]:
                print(f"AVISO {rid}: palavra '{w['text']}' cortada pelo in/out de {s['arquivo']}")
        off += s["out"] - s["in"]
    # correções de grafia (o que foi dito, grafado como no roteiro)
    fixes = {norm(k): v for k, v in reel.get("correcoes", {}).items()}
    for w in words:
        k = norm(w["text"])
        if k in fixes:
            punct = re.findall(r"[.,!?…]+$", w["text"])
            w["text"] = fixes[k] + (punct[0] if punct else "")
    json.dump({"duracao": round(off, 3), "palavras": words, "niveis_cena": reel.get("_niveis", [])}, open(f"{workdir}/base/{rid}_palavras.json", "w"),
              ensure_ascii=False, indent=1)
    return out, off


if __name__ == "__main__":
    workdir, spec = sys.argv[1], json.load(open(sys.argv[2]))
    only = set(sys.argv[3:])
    for reel in spec["reels"]:
        if only and reel["id"] not in only:
            continue
        out, d = build(workdir, reel)
        print(f"{reel['id']}: {d:.2f}s -> {out}")
        for n in reel.get("_niveis", []):
            print(f"   {n['cena']}: {n['lufs_antes']} LUFS, ganho {n['ganho_db']:+} dB")
