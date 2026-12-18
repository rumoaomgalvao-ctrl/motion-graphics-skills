#!/usr/bin/env python3
"""Capas SPEC v4 §4: 1080x1920, área segura 3:4 (y 240-1680), fundo #0B1220 com textura do
próprio vídeo (quadro desfocado e escurecido), título Archivo 900 104/118 tracking .02em,
creme #FFF9EC, 1 palavra dourada #F5B301, contorno 10, Vitinho grande recortado (PNG alpha).

Uso: capas_v4.py <workdir> <capas.json>
capas.json: [{"id", "linhas": [..], "destaque": [..], "vitinho": "react/...png",
              "fundo_video": "finais/..mp4", "fundo_t": 3.0,
              "cena": {"video": "cenas/..mp4", "t": 3, "dy": 480, "zoom": 1.0}, "sufixo": "_v2"}]
"cena" (v7) troca o PNG react por um quadro limpo da cena aprovada.
Também gera <id>_capa_mini.png (270x480) para o teste de miniatura.
"""
import json, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageEnhance, ImageFilter  # noqa: E402
import v4  # noqa: E402
from render_corte import limpa_react  # noqa: E402

W, H = 1080, 1920


def capa(workdir, c):
    bg = Image.new("RGBA", (W, H), v4.cor("fundo"))
    if c.get("fundo_video"):
        tmp = f"{workdir}/chk/_capa_bg.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(c.get("fundo_t", 2)), "-i",
                        f"{workdir}/{c['fundo_video']}", "-frames:v", "1", tmp], check=True)
        fr = Image.open(tmp).convert("RGB").resize((W, H)).filter(ImageFilter.GaussianBlur(18))
        fr = ImageEnhance.Brightness(fr).enhance(0.55)
        bg = Image.blend(bg, fr.convert("RGBA"), 0.45)
    size = 104
    while True:
        t = v4.texto(c["linhas"], size, 900, fill="creme", stroke=10, destaque=c.get("destaque"),
                     cor_destaque="dourado", lh=int(size * 118 / 104), sombra=(0, 8, 160))
        if t.width - 2 * 24 <= 952 or size <= 80:
            break
        size -= 4
    if c.get("cena"):
        # v7: "Vitinho grande (frame da cena aprovada)": quadro limpo da cena, sem recorte,
        # descido `dy` px e fundido no fundo por um degradê no topo
        cn = c["cena"]
        tmp = f"{workdir}/chk/_capa_cena.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(cn["t"]), "-i", f"{workdir}/{cn['video']}",
                        "-frames:v", "1", tmp], check=True)
        z = cn.get("zoom", 1.0)
        fr = Image.open(tmp).convert("RGBA").resize((int(W * z), int(H * z)), Image.LANCZOS)
        fr = fr.crop((int((fr.width - W) / 2 + cn.get("dx", 0)), 0, int((fr.width + W) / 2 + cn.get("dx", 0)), fr.height))
        dy, fade = cn.get("dy", 480), cn.get("fade", 320)
        m = Image.new("L", fr.size, 255)
        for y in range(fade):
            m.paste(int(255 * (y / fade) ** 1.4), (0, y, W, y + 1))
        fr.putalpha(m)
        bg.alpha_composite(fr.crop((0, 0, W, H - dy)), (0, dy))
    else:
        vit = limpa_react(f"{workdir}/{c['vitinho']}", 1120, corte=c.get("corte", 0.78))
        v4.cola(bg, vit, 540, 1680 - vit.height + 60, "topo")
    v4.cola(bg, t, 540, 300, "topo")
    v4.cola(bg, v4.marca(), 64, 1508, "esq-topo")
    out = f"{workdir}/finais/{c['id']}_capa{c.get('sufixo', '')}.png"
    bg.convert("RGB").save(out)
    bg.convert("RGB").resize((270, 480), Image.LANCZOS).save(f"{workdir}/chk/{c['id']}_capa_mini.png")
    return out, size


if __name__ == "__main__":
    wd = sys.argv[1]
    for c in json.load(open(sys.argv[2])):
        o, s = capa(wd, c)
        print(o, "titulo", s, "px")
