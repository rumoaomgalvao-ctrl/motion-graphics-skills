#!/usr/bin/env python3
"""Etapa 4 — QA técnico automático de finais/*.mp4 + contact sheets.
Checa: 1080x1920, 30fps, H.264, AAC 48k, duração, loudness integrado (alvo -14
±1.5 LUFS), true peak <= -1.0 dBTP, frames pretos, silêncio total.
Grava qa/qa-tecnico.json e contact-sheets/<id>.jpg. Sai com código 1 se algo falhar.

Também varre termos proibidos (spec.json "proibidos" + PROIBIDOS_PADRAO) no texto de
tela do spec, na fala (base/<id>_palavras.json) e em legendas-de-post.md. Achado vira
erro, exceto em reel com "pendente" no spec, que é listado como pendente.

Duração: spec.reels[].duracao [min, max] (ou "duracao_padrao" no topo); sem isso, 8-60 s.
LRA <= 11 LU e silêncio > 0.6 s são medidos (silêncio só vira erro sem "silencio_ok" no reel).
Cortes (corte*.json no workdir) também têm o texto de tela varrido.
Contact sheet no formato v4: 1 quadro a cada 5 s, 4x3, 270x480.

Uso: qa.py <workdir>
"""
import glob, json, os, re, subprocess, sys

workdir = sys.argv[1]
PROIBIDOS_PADRAO = ["60%", "60 %", "sessenta por cento", "corta 60", "corte de 60", "cortar 60", "comente teste"]


def norm(t):
    import unicodedata
    t = unicodedata.normalize("NFKD", t.lower())
    return " ".join("".join(c for c in t if not unicodedata.combining(c)).split())


spec = {}
if os.path.exists(f"{workdir}/spec.json"):
    spec = json.load(open(f"{workdir}/spec.json"))
reels_spec = {r["id"]: r for r in spec.get("reels", [])}
for cf in glob.glob(f"{workdir}/corte*.json"):
    c = json.load(open(cf))
    reels_spec.setdefault(c["id"], c)
proibidos = [norm(x) for x in dict.fromkeys(PROIBIDOS_PADRAO + spec.get("proibidos", []))]
post = norm(open(f"{workdir}/legendas-de-post.md").read()) if os.path.exists(f"{workdir}/legendas-de-post.md") else ""


def varre(rid):
    achados = []
    rs = reels_spec.get(rid, {})
    tela = norm(json.dumps({k: v for k, v in rs.items() if k not in ("pendente", "correcoes")}, ensure_ascii=False))
    for el in rs.get("elementos", []):
        if el.get("tipo") == "contador" and "%" in json.dumps(el, ensure_ascii=False):
            achados.append("tela: contador em %")
    pw = f"{workdir}/base/{rid}_palavras.json"
    fala = norm(" ".join(w["text"] for w in json.load(open(pw))["palavras"])) if os.path.exists(pw) else ""
    for t in proibidos:
        if t in tela: achados.append(f"tela: '{t}'")
        if t in fala: achados.append(f"fala: '{t}'")
    return achados


os.makedirs(f"{workdir}/contact-sheets", exist_ok=True)
os.makedirs(f"{workdir}/qa", exist_ok=True)
res, bad = {}, False
for f in sorted(glob.glob(f"{workdir}/finais/*_final.mp4")):
    rid = os.path.basename(f)[:-10]
    p = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", f],
                                  capture_output=True, text=True).stdout)
    v = next(s for s in p["streams"] if s["codec_type"] == "video")
    a = next((s for s in p["streams"] if s["codec_type"] == "audio"), None)
    ln = subprocess.run(["ffmpeg", "-v", "info", "-i", f, "-af", "ebur128=peak=true", "-f", "null", "-"],
                        capture_output=True, text=True).stderr
    summ = ln[ln.rfind("Summary:"):]
    I = float(re.search(r"I:\s+(-?[\d.]+) LUFS", summ).group(1))
    TP = float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", summ).group(1))
    LRA = float(re.search(r"LRA:\s+(-?[\d.]+) LU", summ).group(1))
    sd = subprocess.run(["ffmpeg", "-v", "info", "-i", f, "-af", "silencedetect=n=-45dB:d=0.6", "-vn", "-f", "null",
                         "-"], capture_output=True, text=True).stderr
    silencios = [(float(a), float(b)) for a, b in re.findall(r"silence_start: (-?[\d.]+)[\s\S]*?silence_end: ([\d.]+)", sd)]
    bd = subprocess.run(["ffmpeg", "-v", "info", "-i", f, "-vf", "blackdetect=d=0.1:pix_th=0.06", "-an", "-f",
                         "null", "-"], capture_output=True, text=True).stderr
    blacks = re.findall(r"black_start:([\d.]+)", bd)
    r = {"duracao_s": round(float(p["format"]["duration"]), 2), "res": f"{v['width']}x{v['height']}",
         "fps": v["r_frame_rate"], "vcodec": v["codec_name"], "acodec": a and a["codec_name"],
         "asr": a and a["sample_rate"], "lufs_i": I, "true_peak_dbtp": TP, "lra": LRA,
         "silencios_maiores_0_6s": [[round(a, 2), round(b, 2)] for a, b in silencios], "frames_pretos_em": blacks}
    errs = []
    if r["res"] != "1080x1920": errs.append("resolução")
    if r["fps"] != "30/1": errs.append("fps")
    if r["vcodec"] != "h264" or r["acodec"] != "aac": errs.append("codec")
    if not (-15.5 <= I <= -12.5): errs.append(f"loudness {I}")
    if TP > -1.0: errs.append(f"true peak {TP}")
    if blacks: errs.append("frame preto")
    if LRA > 11: errs.append(f"LRA {LRA}")
    if silencios and not reels_spec.get(rid, {}).get("silencio_ok"): errs.append(f"silêncio {r['silencios_maiores_0_6s']}")
    dmin, dmax = reels_spec.get(rid, {}).get("duracao", spec.get("duracao_padrao", [8, 60]))
    if not (dmin <= r["duracao_s"] <= dmax): errs.append(f"duração fora de {dmin}-{dmax}")
    achados = varre(rid)
    if achados and reels_spec.get(rid, {}).get("pendente"):
        r["pendente"] = reels_spec[rid]["pendente"]
        r["proibidos_pendentes"] = achados
    else:
        errs += [f"proibido {a}" for a in achados]
    r["ok"], r["erros"] = not errs, errs
    bad |= bool(errs)
    res[rid] = r
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f, "-vf",
                    "fps=1/5,scale=270:480,drawtext=text='%{pts\\:hms}':fontcolor=yellow:fontsize=16:x=4:y=4:"
                    "box=1:boxcolor=black,tile=4x3", "-frames:v", "1", f"{workdir}/contact-sheets/{rid}.jpg"],
                   check=True)
    print(f"{rid}: {'OK' if not errs else 'FALHA ' + ', '.join(errs)} | {r['duracao_s']}s {r['res']} "
          f"{r['fps']} I={I} TP={TP}")
post_achados = [t for t in proibidos if t in post]
if post_achados:
    bad = True
    res["_legendas_de_post"] = {"ok": False, "erros": [f"proibido '{t}'" for t in post_achados]}
    print("legendas-de-post.md: FALHA proibido", post_achados)
json.dump(res, open(f"{workdir}/qa/qa-tecnico.json", "w"), ensure_ascii=False, indent=1)
sys.exit(1 if bad else 0)
