#!/usr/bin/env python3
"""QA v8 (SPEC v8 §8): ffprobe, bytes dos insumos (<=9.5 MB), loudness/true peak, silencedetect integral (-45 dB, 0.60 s),
cauda final <= 0.40 s, legenda x voz (todo chunk intersecta fala; chunk em silêncio > 0.25 s reprova; tolerância 120 ms),
trocas de react (<=4) e punches (<=2), duração 36-48 s, borda verde, termos proibidos, contact sheet a cada 2 s e
quadros-chave (0 s, payoff, início da fala, pergunta, último). Lê tmp_<id>/log.json do render_v8.py.

Uso: qa_v8.py <workdir> [id ...]   -> finais/qa-v8.json, finais/contact-<Cxx>.jpg, finais/keyframes-<Cxx>.jpg
"""
import glob, json, os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
import render_v8 as R  # noqa: E402

PROIBIDOS = ["calculadora", "produto", "venda", "link", "segue aí", "segue ai", "comente teste", "60%", "60 %"]


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def norm(t):
    import unicodedata
    t = unicodedata.normalize("NFKD", t.lower())
    return " ".join("".join(c for c in t if not unicodedata.combining(c)).split())


def qa_um(wd, final, log):
    cid = log["id"]
    short = cid.split("_")[0]
    p = json.loads(sh(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", final]).stdout)
    v = next(s for s in p["streams"] if s["codec_type"] == "video")
    a = next(s for s in p["streams"] if s["codec_type"] == "audio")
    r = {"id": cid, "arquivo": os.path.basename(final), "bytes": os.path.getsize(final),
         "duracao_s": round(float(p["format"]["duration"]), 2), "res": f"{v['width']}x{v['height']}", "fps": v["r_frame_rate"],
         "vcodec": v["codec_name"], "profile": v.get("profile"), "pix_fmt": v["pix_fmt"], "acodec": a["codec_name"],
         "asr": a["sample_rate"], "canais": a["channels"], "faststart": None}
    head = open(final, "rb").read(65536)
    r["faststart"] = head.find(b"moov") != -1 and (head.find(b"mdat") == -1 or head.find(b"moov") < head.find(b"mdat"))
    ln = sh(["ffmpeg", "-v", "info", "-i", final, "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr
    s = ln[ln.rfind("Summary:"):]
    r["lufs_i"] = float(re.search(r"I:\s+(-?[\d.]+) LUFS", s).group(1))
    r["lra"] = float(re.search(r"LRA:\s+(-?[\d.]+) LU", s).group(1))
    r["true_peak_dbtp"] = float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", s).group(1))
    sd = sh(["ffmpeg", "-v", "info", "-i", final, "-af", "silencedetect=noise=-45dB:d=0.60", "-vn", "-f", "null", "-"]).stderr
    r["silencedetect_45db_0.60"] = re.findall(r"silence_start: (-?[\d.]+)", sd)
    # máscara de voz a partir do áudio final
    wav = f"{wd}/tmp_{cid}/final_audio_check.wav"
    sh(["ffmpeg", "-v", "error", "-y", "-i", final, "-vn", "-ac", "1", "-ar", "16000", wav])
    pcm = R.pcm(wav)
    db = R.db_janelas(pcm)
    sil, thr = R.corridas_silencio(db, folga=30)
    r["limiar_voz_db"] = round(float(thr), 1)
    r["maior_silencio_continuo_s"] = round(max([b - a_ for a_, b in sil] + [0]), 2)
    r["silencios_acima_0.60_mascara"] = [[round(a_, 2), round(b, 2)] for a_, b in sil if b - a_ > 0.60]
    dur = len(pcm) / 16000
    cauda = max([b - a_ for a_, b in sil if b >= dur - 0.05] + [0])
    r["silencio_final_s"] = round(cauda, 2)
    # transição fonte -> Vitinho: silêncio contínuo ao redor do freeze
    f0, f1 = log["freeze"]
    ao_redor = [b - a_ for a_, b in sil if a_ <= f1 + 0.2 and b >= f0 - 0.2]
    r["silencio_na_transicao_s"] = round(max(ao_redor + [0]), 2)
    mudo = db < thr
    tab, falhas = [], []
    for g in log["legendas"]:
        i0, i1 = int(max(0, g["t0"] - 0.12) / 0.02), int((g["t1"] + 0.12) / 0.02)
        j0, j1 = int(g["t0"] / 0.02), int(g["t1"] / 0.02)
        tem_fala = bool((~mudo[i0:i1 + 1]).any())
        run = mx = 0
        for m in mudo[j0:j1 + 1]:
            run = run + 1 if m else 0
            mx = max(mx, run)
        mx *= 0.02
        ok = tem_fala and mx <= 0.25
        tab.append({**g, "tem_fala": tem_fala, "silencio_no_chunk_s": round(mx, 2), "ok": ok})
        if not ok:
            falhas.append(f"{g['t0']}-{g['t1']} '{g['txt']}'")
    r["legendas"] = tab
    erros = []
    if r["res"] != "1080x1920": erros.append("resolução")
    if r["fps"] != "30/1": erros.append("fps")
    if r["vcodec"] != "h264" or r["acodec"] != "aac" or r["asr"] != "48000" or r["canais"] != 2: erros.append("codec/áudio")
    if not r["faststart"]: erros.append("faststart")
    if not (-15 <= r["lufs_i"] <= -13): erros.append(f"loudness {r['lufs_i']}")
    if r["true_peak_dbtp"] > -1.0: erros.append(f"true peak {r['true_peak_dbtp']}")
    if r["silencedetect_45db_0.60"] or r["silencios_acima_0.60_mascara"]:
        erros.append(f"silêncio > 0.60 s {r['silencios_acima_0.60_mascara'] or r['silencedetect_45db_0.60']}")
    if r["silencio_final_s"] > 0.40: erros.append(f"cauda {r['silencio_final_s']} s > 0.40")
    if r["silencio_na_transicao_s"] > 0.40: erros.append(f"silêncio na transição {r['silencio_na_transicao_s']} s > 0.40")
    if falhas: erros.append(f"legenda sem voz/>0.25 s em silêncio: {falhas}")
    if not (36 <= r["duracao_s"] <= 48): erros.append(f"duração {r['duracao_s']} s fora de 36-48")
    if len(log["reacts"]) - 1 > 4: erros.append("react > 4 trocas")
    if len(log["punches"]) > 2: erros.append("punch > 2")
    if r["bytes"] > 9.5e6 and False: pass
    textos = norm(json.dumps(log["legendas"], ensure_ascii=False))
    ach = [t for t in PROIBIDOS if norm(t) in textos]
    if ach: erros.append(f"termo proibido {ach}")
    # insumos <= 9.5 MB
    ins = {os.path.relpath(x, wd): os.path.getsize(x) for x in glob.glob(f"{wd}/cortes/*.mp4") + glob.glob(f"{wd}/fala-final/*.mp4")
           + glob.glob(f"{wd}/react/*.png")}
    r["insumos_bytes"] = ins
    if any(v_ > 9.5e6 for v_ in ins.values()): erros.append("insumo > 9.5 MB")
    # borda verde (chroma) nos quadros do Vitinho
    t_a, t_b = log["fala_final"]
    verdes = []
    for t in np.linspace(t_a + 0.3, t_b - 0.3, 6):
        fr = np.frombuffer(sh_bytes(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", final, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]),
                           np.uint8).reshape(1920, 1080, 3).astype(int)[1114:]
        rr, gg, bb = fr[..., 0], fr[..., 1], fr[..., 2]
        verdes.append(float(((gg - np.maximum(rr, bb)) > 25).mean()))
    r["borda_verde_fracao_max"] = round(max(verdes), 5)
    if max(verdes) > 0.002: erros.append(f"verde residual {max(verdes):.4f}")
    # contact sheet a cada 2 s + quadros-chave
    cs = f"{wd}/finais/contact-{short}.jpg"
    sh(["ffmpeg", "-v", "error", "-y", "-i", final, "-vf", "fps=1/2,scale=270:480,drawtext=text='%{pts\\:hms}':fontcolor=yellow:fontsize=18:x=4:y=4:box=1:boxcolor=black,tile=6x4",
        "-frames:v", "1", cs])
    ts = [0.0, log["fonte"][1] - 0.2, log["fala_final"][0] + 0.4, log["pergunta"][0] + 0.45, r["duracao_s"] - 0.05]
    ims = []
    for t in ts:
        b = sh_bytes(["ffmpeg", "-v", "error", "-ss", f"{max(0, t):.2f}", "-i", final, "-frames:v", "1", "-vf", "scale=432:768", "-f", "image2pipe", "-vcodec", "png", "-"])
        import io
        ims.append(Image.open(io.BytesIO(b)).convert("RGB"))
    kf = Image.new("RGB", (432 * 5, 768))
    for i, im in enumerate(ims):
        kf.paste(im, (i * 432, 0))
    kf.save(f"{wd}/finais/keyframes-{short}.jpg", quality=88)
    r["erros"], r["ok"] = erros, not erros
    return r


def sh_bytes(cmd):
    return subprocess.run(cmd, capture_output=True).stdout


if __name__ == "__main__":
    wd = sys.argv[1]
    ids = sys.argv[2:]
    res = {}
    for lg in sorted(glob.glob(f"{wd}/tmp_C0*/log.json")):
        log = json.load(open(lg))
        if ids and log["id"].split("_")[0] not in ids:
            continue
        res[log["id"]] = qa_um(wd, log["arquivo"], log)
        r = res[log["id"]]
        print(log["id"], "OK" if r["ok"] else "FALHA", r["duracao_s"], r["lufs_i"], r["true_peak_dbtp"], r["erros"])
    out = f"{wd}/finais/qa-v8.json"
    json.dump(res, open(out, "w"), ensure_ascii=False, indent=1)
    print(out)
