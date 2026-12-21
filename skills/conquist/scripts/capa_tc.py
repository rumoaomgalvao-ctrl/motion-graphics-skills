#!/usr/bin/env python3
"""Capa 1080x1920 no padrão /conquist: fundo #0B1220, Montserrat Black, Vitinho recortado. uso: capa_tc.py <folha> <pose> <saida.png> <destaque> <linha> [linha...]"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import react_tela_cheia as T
from PIL import Image, ImageDraw, ImageFilter
folha, pose, out, dest = sys.argv[1:5]; linhas = sys.argv[5:]; ds = {T.norm(x) for x in dest.split("|")}
assert not os.path.exists(out), "não sobrescreve"
im = Image.new("RGBA",(T.W,T.H),(11,18,32,255)); g = Image.new("RGBA",im.size,(0,0,0,0))
ImageDraw.Draw(g).ellipse([90,760,990,1660],fill=(255,206,0,70)); im.alpha_composite(g.filter(ImageFilter.GaussianBlur(150)))
p = T.poses(folha,1.95 if pose=='chocado' else 1.75)[pose]; a = p[...,3:]/255; p = np.dstack([p[...,:3]/np.maximum(a,1e-3),p[...,3]]).clip(0,255).astype(np.uint8); s = Image.fromarray(p,"RGBA")
s = s.crop(s.getbbox()); al = np.array(s.getchannel("A")).astype(float); cx = np.where(al[60:350].sum(0)>0)[0].mean()
T.cola(im,s,0 if pose=='chocado' else round(540-cx),790,anc="e")
import re
im2 = T.texto([[(w,T.AM if T.norm(w) in ds else T.BR) for w in re.findall(r"R\$ \S+|\S+",l)] for l in linhas],150,contorno=.05,maxpx=940)
T.cola(im,im2,540,235-40,anc="t"); m = T.texto([[("@conquiste.independencia",(255,255,255,235))]],36,peso=800,contorno=.09); T.cola(im,m,540,1590)
im.convert("RGB").save(out); im.convert("RGB").resize((270,480),Image.LANCZOS).save(out.replace("finais/","chk/").replace(".png","_270.png"))
