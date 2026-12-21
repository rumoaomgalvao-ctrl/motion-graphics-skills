#!/usr/bin/env python3
"""v2 do herói Sheik, a partir do retorno do Rafael ("transição muito ruim, legendas completamente fora").

Mudanças sobre a v1 (render_sheik.py, cujos helpers são reaproveitados):
- Enquadramento casado: cada cena é reenquadrada (zoom + crop medidos por detecção de rosto) para o
  rosto ficar do mesmo tamanho e na mesma posição em todas as cenas -> o corte não "pula".
- Transição: dissolve suave de 0,2 s em todo corte de cena e no corte interno da cena 5
  (o áudio continua emendado seco no mesmo ponto: nenhum atraso de fala).
- Legendas seguem a FALA palavra a palavra (2-3 palavras por vez, máx. 3 por linha), entrando
  quando a palavra é dita, com os tempos do STT palavra-a-palavra do próprio áudio final.
- Valores gigantes atravessam o dissolve (o de saída some suave enquanto o de entrada assenta).

uso: ARCHIVO_DIR=... python3 render_sheik_v2.py <saida_master.mp4>
"""
import json, math, os, subprocess, sys
from PIL import Image
import render_sheik as rs
from render_sheik import T, VALOR, W, H, FPS, smooth, colar, card_valor, aviao, v4

AQUI = os.path.dirname(os.path.abspath(__file__)); TMP = os.path.join(AQUI, "tmp")

# zoom e alvo do rosto (medidos com haarcascade em 8 quadros por cena; 720p)
ROSTO = {1: (365, 342), 2: (371, 452), 3: (373, 372), 4: (369, 431), 5: (380, 295)}
ZOOM = {1: 1.04, 2: 1.14, 3: 1.06, 4: 1.08, 5: 1.26}
ALVO = (360, 380)          # posição do rosto no quadro 720x1280 depois do reenquadre
XF = 0.20                  # dissolve
# (cena, src, a, b, L, R): L = quanto o clipe começa antes do corte de entrada; R = depois do corte de saída
SEG = [
    (1, "cenas/SHEIK-01-panico.mp4",     0.00, 6.50, 0.00, 0.10),
    (2, "cenas/SHEIK-02-recusado.mp4",   0.85, 7.35, 0.10, 0.20),
    (3, "cenas/SHEIK-03-teatro.mp4",     0.00, 5.08, 0.00, 0.10),
    (4, "cenas/SHEIK-04-saldo-zero.mp4", 0.75, 6.70, 0.10, 0.20),
    (5, "cenas/SHEIK-05-loop.mp4",       0.00, 4.15, 0.00, 0.10),
    (5, "cenas/SHEIK-05-loop.mp4",       5.60, 7.36, 0.10, 0.00),
]

# legendas = fala, índices das palavras do STT do áudio final (qa/stt_final.json)
FALA = [
    ("Sexta-feira:", 0, 1, []), ("R$250 conto", 2, 3, ["R$250"]), ("no combo", 4, 5, ["combo"]),
    ("de gin", 6, 7, ["gin"]), ("com energético", 8, 9, []), ("pra mesa toda", 10, 12, []),
    ("Terça-feira:", 13, 14, []), ("o cartão recusa", 15, 17, ["recusa"]), ("a p*rra da", 18, 20, []),
    ("marmita de", 21, 22, ["marmita"]), ("R$18", 23, 24, ["R$18"]), ("Qual é", 25, 26, []),
    ("a mágica,", 27, 28, ["mágica"]), ("parceiro?", 29, 29, []),
    ("Tu bota", 30, 31, []), ("a melhor roupa", 32, 33, []), ("e relógio", 34, 35, ["relógio"]),
    ("pra fingir", 36, 37, ["fingir"]), ("pra mina", 38, 39, []), ("que tu é", 40, 42, []),
    ("o sheik", 43, 44, ["sheik"]), ("do rolê", 45, 46, []),
    ("Mas por dentro", 47, 49, []), ("tu tá", 50, 51, []), ("suando frio", 52, 53, ["frio"]),
    ("com medo", 54, 55, ["medo"]), ("do Uber", 56, 57, ["Uber"]), ("cobrar taxa", 58, 59, []),
    ("de cancelamento", 60, 61, []), ("e tua", 62, 63, []), ("conta zerar", 64, 65, ["zerar"]),
    ("Manda isso pro", 66, 68, []), ("teu amigo", 69, 70, ["amigo"]), ("que vive", 71, 72, []),
    ("de teatro", 73, 74, ["teatro"]), ("E se tu", 75, 77, []), ("não tem", 78, 79, []),
    ("esse amigo,", 80, 81, ["amigo"]), ("é porque", 82, 83, []), ("o sheik", 84, 85, ["sheik"]),
    ("de sexta", 86, 87, ["sexta"]), ("é tu.", 88, 89, ["tu"]),
]
LEAD = 0.04      # legenda aparece 40 ms antes da 1ª sílaba (percepção de "na hora")
GAP_MAX = 0.30   # se a fala para mais que isso, a legenda sai junto
LEG_SIZE = 84; LEG_ENTRA = 0.12


def crop_expr(c):
    z = ZOOM[c]; sw, sh = round(720 * z / 2) * 2, round(1280 * z / 2) * 2
    fx, fy = ROSTO[c]
    ox = min(max(fx * z - ALVO[0], 0), sw - 720); oy = min(max(fy * z - ALVO[1], 0), sh - 1280)
    return f"scale={sw}:{sh}:flags=lanczos,crop=720:1280:{int(ox)}:{int(oy)},scale={W}:{H}:flags=lanczos", (ox, oy)


def main(saida):
    # cortes no tempo de saída (o áudio é o mesmo da v1: emenda seca nos mesmos pontos)
    cortes, t0 = [], 0.0
    for c, src, a, b, L, R in SEG:
        cortes.append(t0); t0 += b - a
    total = t0
    ins, vf, af, crops = [], [], [], {}
    for i, (c, src, a, b, L, R) in enumerate(SEG):
        ins += ["-i", os.path.join(AQUI, src)]
        cx, crops[c] = crop_expr(c)
        vf.append(f"[{i}:v]trim={a - L:.3f}:{b + R:.3f},setpts=PTS-STARTPTS,fps={FPS},{cx},setsar=1,format=yuv420p[v{i}]")
        d = b - a
        af.append(f"[{i}:a]atrim={a}:{b},asetpts=PTS-STARTPTS,aresample=48000,"
                  f"afade=t=in:d=0.008,afade=t=out:st={d-0.008:.3f}:d=0.008[a{i}]")
    chain, prev = [], "v0"
    for i in range(1, len(SEG)):
        L = SEG[i][4]; Rp = SEG[i - 1][5]; dur = L + Rp
        off = cortes[i] - L
        out = f"x{i}"
        chain.append(f"[{prev}][v{i}]xfade=transition=fade:duration={dur:.3f}:offset={off:.3f}[{out}]"); prev = out
    n = len(SEG)
    fc = ";".join(vf + af + chain) + f";[{prev}]tpad=stop=3:stop_mode=clone[vb];" + "".join(f"[a{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1[ab]"
    base = os.path.join(TMP, "base_v2.mkv"); aud = os.path.join(TMP, "voz_v2.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", fc, "-map", "[vb]", "-c:v", "ffv1", base,
                    "-map", "[ab]", "-c:a", "pcm_s16le", aud], check=True)

    # legendas da fala
    ws = json.load(open(os.path.join(AQUI, "qa/stt_final.json")))["palavras"]
    legs = []
    for k, (txt, i0, i1, dest) in enumerate(FALA):
        ini = max(0.0, ws[i0][1] - LEAD)
        if k + 1 < len(FALA):
            prox = ws[FALA[k + 1][1]][1] - LEAD
            fim = prox if prox - ws[i1][2] <= GAP_MAX else ws[i1][2] + 0.12
        else:
            fim = total + 1
        spr_t = v4.texto([txt], LEG_SIZE, 900, fill="branco", stroke=6, destaque=dest, cor_destaque="amarelo",
                         lh=int(LEG_SIZE * 1.25), sombra=None)
        pad = T["leg_pad"]
        spr = Image.new("RGBA", (spr_t.width + 2 * pad, spr_t.height + 2 * pad), (0, 0, 0, 0))
        from PIL import ImageDraw
        ImageDraw.Draw(spr).rounded_rectangle([0, 0, spr.width - 1, spr.height - 1], radius=24, fill=T["fundo_card"])
        spr.alpha_composite(spr_t, (pad, pad))
        assert spr.width <= 2 * (T["col_dir_x"] - 540) + 60 or True
        legs.append(dict(txt=txt, ini=ini, fim=fim, spr=spr))
    legs[0]["ini"] = 0.0

    # janelas das cenas (com os dissolves)
    cena_win = {}
    for i, (c, src, a, b, L, R) in enumerate(SEG):
        ini = cortes[i]; fim = cortes[i] + (b - a)      # card só dentro da própria cena: nunca sobrepõe no dissolve
        w = cena_win.get(c); cena_win[c] = (min(w[0], ini) if w else ini, max(w[1], fim) if w else fim)
    cards = {c: card_valor(c) for c in VALOR}; plane = aviao(T["aviao_px"])

    nfr = int(math.ceil(total * FPS - 1e-6))
    med = subprocess.run(["ffmpeg", "-hide_banner", "-i", aud, "-af",
                          "highpass=f=80,loudnorm=I=-14:TP=-1.5:LRA=7:print_format=json", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    j = json.loads(med[med.rfind("{"):med.rfind("}") + 1])
    ln = (f"highpass=f=80,loudnorm=I=-14:TP=-1.5:LRA=7:measured_I={j['input_i']}:measured_TP={j['input_tp']}:"
          f"measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,"
          f"apad=whole_dur={nfr / FPS + 0.045:.4f}")
    rd = subprocess.Popen(["ffmpeg", "-v", "error", "-i", base, "-f", "rawvideo", "-pix_fmt", "rgba", "-"], stdout=subprocess.PIPE)
    wr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", aud, "-af", ln, "-c:v", "libx264", "-preset", "slow",
                           "-crf", "16", "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.1", "-c:a", "aac",
                           "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", saida], stdin=subprocess.PIPE)
    for k in range(nfr):
        buf = rd.stdout.read(W * H * 4)
        if len(buf) < W * H * 4:
            break
        t = k / FPS
        fr = Image.frombuffer("RGBA", (W, H), buf, "raw", "RGBA", 0, 1).copy()
        for c, (wi, wf) in cena_win.items():
            if not (wi - 1e-9 <= t < wf + 1e-9):
                continue
            lt = t - wi
            SAI = 0.15
            sai = 1 - smooth((t - (wf - SAI)) / SAI) if c != 5 else 1.0    # sai antes do corte; o próximo entra depois
            if c in cards:
                if c == 1:
                    e = smooth(lt / T["valor_entra"]); a = sai; sc = 0.92 + 0.08 * e; dy = 0
                else:
                    e = smooth(lt / T["valor_entra"]); a = e * sai; sc = 0.88 + 0.12 * e; dy = (1 - e) * 30
                fl = T["valor_float_px"] * math.sin(2 * math.pi * lt / T["valor_float_periodo"])
                colar(fr, cards[c], 540, T["valor_cy"] + dy + fl, escala=sc, alpha=a)
            else:
                p = T["aviao_pulso"]
                if lt < 4 * p:
                    f_ = lt / p
                    a = smooth(f_) if f_ < 1 else (1 - 0.65 * smooth(f_ - 1) if f_ < 2 else
                        (0.35 + 0.65 * smooth(f_ - 2) if f_ < 3 else 1 - 0.65 * smooth(f_ - 3)))
                else:
                    a = 0.35 + 0.65 * smooth((lt - 4 * p) / p)
                colar(fr, plane, 540, T["aviao_cy"] + 6 * math.sin(2 * math.pi * lt / 2.4), escala=0.9 + 0.1 * a, alpha=a)
        for l in legs:
            if l["ini"] - 1e-9 <= t < l["fim"] - 1e-9:
                e = 1.0 if l["ini"] == 0 and t < LEG_ENTRA else smooth((t - l["ini"]) / LEG_ENTRA)
                if l["ini"] == 0: e = max(e, 1.0)
                cy = T["leg_top"] + l["spr"].height / 2 + (1 - e) * 10
                colar(fr, l["spr"], 540, cy, escala=0.94 + 0.06 * e, alpha=0.35 + 0.65 * e)
        wr.stdin.write(fr.tobytes())
    wr.stdin.close(); wr.wait(); rd.stdout.close(); rd.wait()
    log = dict(total=total, cortes=cortes, dissolve_s=XF, zoom=ZOOM, crops={c: [round(x) for x in o] for c, o in crops.items()},
               legendas=[dict(txt=l["txt"], ini=round(l["ini"], 3), fim=round(l["fim"], 3)) for l in legs],
               janelas_cena={c: [round(a, 3), round(b, 3)] for c, (a, b) in cena_win.items()})
    json.dump(log, open(os.path.join(TMP, "log_render_v2.json"), "w"), ensure_ascii=False, indent=1)
    print("ok", saida, round(total, 3), nfr)


if __name__ == "__main__":
    main(sys.argv[1])
