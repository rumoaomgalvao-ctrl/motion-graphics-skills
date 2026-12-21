#!/usr/bin/env python3
"""REACT TELA CHEIA (padrão /conquist, pedido do Rafael em 2026-12-21): vídeo-fonte em 9:16 cheio, Vitinho recortado
(sem fundo) por cima, no canto inferior esquerdo, trocando de reação nas viradas da fala; legenda palavra a palavra.

Uso: react_tela_cheia.py <workdir> <cfg.json> [--quadros t,t,..] [--fonte montserrat] [--saida nome.mp4]
Tempos do JSON são da FONTE (segundos do bruto); o script remapeia depois de encurtar as pausas.
Tudo entra e sai com ease-in-out (ez). FONTES_DIR = pasta com <fonte>-latin-<peso>-normal.woff2."""
import argparse, json, multiprocessing as mp, os, re, subprocess, unicodedata
from functools import lru_cache
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
W, H, FPS = 1080, 1920, 30
FD = os.environ.get("FONTES_DIR", os.path.expanduser("~/conquiste-work/fonts"))
AM, BR, PT = (255,206,0,255), (255,255,255,255), (0,0,0,255)
FAM = "montserrat"
# folha oficial REACT-folha-5-emocoes_chroma (2288x1088): janela x de cada pose
FOLHA = {"chocado":(0,575), "concordando":(470,965), "rindo":(965,1428), "pensando":(1428,1852), "apontando":(1852,2288)}
LEG_Y, CX_LEG = 1195, 540

def ez(x):
    x = min(1.0, max(0.0, x)); return x*x*x*(x*(6*x-15)+10)   # acelera devagar, freia devagar
def norm(s):
    s = unicodedata.normalize("NFD", s.lower()); return re.sub(r"[^a-z0-9%]", "", "".join(c for c in s if unicodedata.category(c) != "Mn"))

@lru_cache(None)
def fonte(sz, peso=900):
    p = f"{FD}/{FAM}-latin-{400 if FAM=='anton' else peso}-normal.woff2"; return ImageFont.truetype(p, int(sz))

def texto(linhas, sz, cores=None, peso=900, contorno=.085, lh=1.12, sombra=True, maxpx=952, align="c"):
    """linhas: [[(palavra,cor),...],...]. Contorno fino + sombra difusa (nada de traço grosso colado)."""
    f = fonte(sz, peso)
    esp = f.getlength(" ")*1.05
    larg = lambda l: sum(f.getlength(p) for p,_ in l)+esp*(len(l)-1)
    m = max(map(larg, linhas))
    if m > maxpx: return texto(linhas, int(sz*maxpx/m), cores, peso, contorno, lh, sombra, maxpx, align)
    st = max(2, round(sz*contorno)); pad = st+34; asc = f.getbbox("ÁÉ")[1]; h1 = f.getbbox("ÁÇ")[3]-asc
    im = Image.new("L", (int(m+2*pad), int(h1+(len(linhas)-1)*sz*lh+2*pad)), 0); d = ImageDraw.Draw(im); pos = []
    for i, l in enumerate(linhas):
        x = (im.width-larg(l))/2 if align == "c" else pad; y = pad-asc+i*sz*lh
        for p, c in l: pos.append((x,y,p,c)); d.text((x,y),p,font=f,fill=255,stroke_width=st); x += f.getlength(p)+esp
    out = Image.new("RGBA", im.size, (0,0,0,0))
    if sombra:
        sm = Image.new("L", im.size, 0); sm.paste(im,(0,8)); sm = sm.filter(ImageFilter.GaussianBlur(11)).point(lambda v:int(v*.62)); out.putalpha(sm)
    pr = Image.new("RGBA", im.size, PT); pr.putalpha(im); out.alpha_composite(pr); d = ImageDraw.Draw(out)
    for x,y,p,c in pos: d.text((x,y),p,font=f,fill=c)
    return out

def cola(fr, im, x, y, al=1.0, sc=1.0, anc="c"):
    if al <= .01: return
    if abs(sc-1) > .002: im = im.resize((max(1,round(im.width*sc)),max(1,round(im.height*sc))), Image.BICUBIC)
    if al < 1: im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v:int(v*al)))
    if anc == "c": x, y = x-im.width/2, y-im.height/2
    elif anc == "t": x = x-im.width/2
    x, y = round(x), round(y); l, t = max(0,x), max(0,y); r, b = min(W,x+im.width), min(H,y+im.height)
    if r > l and b > t: fr.alpha_composite(im.crop((l-x,t-y,r-x,b-y)),(l,t))

# ---------- Vitinho
def poses(folha, escala):
    im = np.array(Image.open(folha).convert("RGB")).astype(np.float32); out = {}
    for n,(a,b) in FOLHA.items():
        s = im[120:952, a:b]; R,G,B = s[...,0],s[...,1],s[...,2]; mx = np.maximum(R,B)
        al = 1-np.clip((G-mx-25)/120,0,1)                           # chave de croma pelo excesso de verde
        k, lab, st, _ = cv2.connectedComponentsWithStats((al>.5).astype(np.uint8),8)
        g = 1+int(np.argmax(st[1:,4])); al *= cv2.dilate((lab==g).astype(np.uint8),np.ones((5,5)))  # só o corpo principal
        al = np.clip((cv2.GaussianBlur(al,(0,0),.8)-.35)/.6,0,1)     # recua a borda ~1px
        rgb = np.dstack([R,np.minimum(G,mx),B])                       # tira o respingo verde
        p = np.dstack([rgb*al[...,None], al*255])                     # pré-multiplicado
        p = cv2.resize(p,None,fx=escala,fy=escala,interpolation=cv2.INTER_CUBIC).clip(0,255)
        out[n] = p
    return out

def deforma(p, esc, dx=0., inc=0., cab_dy=0., cab_rot=0., resp=0.):
    """balanço do tronco (cresce com a altura), respiração e gesto de cabeça, sem mexer na base."""
    h, w = p.shape[:2]; yy, xx = np.mgrid[0:h,0:w].astype(np.float32); u = 1-yy/h
    pesc = 1-np.clip((yy/esc-255)/130,0,1); pc = pesc*pesc*(3-2*pesc)  # peso da cabeça, solta no pescoço
    lin = np.where(p[int(60*esc),:,3]>90)[0]; cx = lin.mean() if len(lin) else w/2; cy = 300*esc
    mx = xx-dx*u*u-inc*u; my = yy-resp*u-cab_dy*pc
    mx += np.radians(cab_rot)*(yy-cy)*pc; my -= np.radians(cab_rot)*(xx-cx)*pc
    return cv2.remap(p, np.float32(mx), np.float32(my), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)

def gesto(n, d):
    """movimento próprio de cada reação; d = segundos desde que a pose chegou"""
    k = dict(cab_dy=0., cab_rot=0., inc=0.); on = ez(d/.5)
    pulso = lambda a, T, n: (0.5-0.5*np.cos(2*np.pi*(d-a)/T)) if a < d < a+T*n else 0.
    if n == "concordando": k["cab_dy"] = 17*pulso(.25,.62,2)+12*pulso(2.6,.7,2)
    elif n == "chocado": k["cab_rot"] = 4.2*np.sin(2*np.pi*(d-.2)/.55)*(1 if .2<d<1.85 else 0)*ez((d-.2)/.4)*ez((1.85-d)/.6); k["inc"] = -10*on
    elif n == "rindo": a = ez((d-.1)/.3)*ez((2.3-d)/.7); k["cab_dy"] = 9*a*np.sin(2*np.pi*d/.24); k["cab_rot"] = -3*a
    elif n == "pensando": k["cab_rot"] = 3.2*np.sin(2*np.pi*d/3.8)*on; k["cab_dy"] = 5*pulso(1.4,1.1,1)
    else: k["inc"] = 16*pulso(.2,.7,2); k["cab_dy"] = 9*pulso(.2,.7,2)
    return k

def icone(n):
    S = 4; s = 150*S; im = Image.new("RGBA",(s,s),(0,0,0,0)); d = ImageDraw.Draw(im); F = (11,18,32,255); Y = AM; C = (255,249,236,255)
    d.ellipse([3*S,3*S,s-3*S,s-3*S], fill=F, outline=Y, width=5*S); q = lambda *c:[v*S for v in c]
    if n == "condominio":
        d.rectangle(q(42,40,78,112),fill=C); d.rectangle(q(82,62,110,112),fill=Y)
        for y in (50,67,84):
            for x in (49,63): d.rectangle(q(x,y,x+9,y+9),fill=F)
        for y in (72,89): d.rectangle(q(92,y,101,y+9),fill=F)
    elif n == "lazer":
        d.ellipse(q(39,39,111,111),fill=C); d.polygon(q(75,59,90,70,84,88,66,88,60,70),fill=F)
        for a,b in (((75,59),(75,40)),((90,70),(109,63)),((84,88),(96,106)),((66,88),(54,106)),((60,70),(41,63))): d.line(q(*a,*b),fill=F,width=5*S)
    elif n == "garagem":
        d.polygon(q(48,74,57,52,93,52,102,74),fill=Y); d.polygon(q(56,72,62,58,88,58,94,72),fill=F); d.rounded_rectangle(q(34,72,116,98),8*S,fill=Y)
        for x in (54,96): d.ellipse(q(x-12,86,x+12,110),fill=C); d.ellipse(q(x-5,93,x+5,103),fill=F)
    else:
        for y in (42,80):
            d.rectangle(q(40,y,46,y+32),fill=C); d.rounded_rectangle(q(48,y+6,66,y+17),5*S,fill=C); d.rectangle(q(46,y+17,110,y+26),fill=Y); d.rectangle(q(104,y+17,110,y+32),fill=C)
    return im.resize((210,210),Image.LANCZOS)

def emendas(video, x0, pausas):
    """pra cada pausa, escolhe onde sair e onde voltar pelo par de quadros mais parecido (rosto no mesmo lugar), sobrando no máx. 0,36 s de respiro"""
    F = np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",video,"-vf",f"fps={FPS},crop=406:720:{x0}:0,scale=102:180,format=gray","-f","rawvideo","-"],capture_output=True,check=True).stdout,np.uint8).reshape(-1,180,102).astype(np.float32)
    out = []
    for p, q, *mx in pausas:      # 3º valor opcional = respiro máximo (use .18 pra tirar um tropeço de fala)
        lim = mx[0] if mx else .36
        i0, i1 = round((p+.05)*FPS), round((q-.05)*FPS); best = None
        for i in range(i0, i1):
            for j in range(i+1, i1+1):
                if (i-i0+i1-j)/FPS+.10 > lim: continue
                c = np.abs(F[i]-F[min(j,len(F)-1)]).mean()+.12*(i-i0+i1-j)
                if best is None or c < best[0]: best = (c,i/FPS,j/FPS)
        out.append(best)
    return out

def morfa(a, b, k):
    """passagem a->b por fluxo óptico: o rosto desliza de uma posição pra outra em vez de aparecer dobrado"""
    ga, gb = [cv2.cvtColor(x,cv2.COLOR_RGB2GRAY) for x in (a,b)]; dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    fab, fba = dis.calc(ga,gb,None), dis.calc(gb,ga,None); h, w = ga.shape; yy, xx = np.mgrid[0:h,0:w].astype(np.float32)
    f1, f2 = [cv2.GaussianBlur(f,(0,0),6) for f in (fab,fba)]
    A = cv2.remap(a,xx-k*f1[...,0],yy-k*f1[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); B = cv2.remap(b,xx-(1-k)*f2[...,0],yy-(1-k)*f2[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    return cv2.addWeighted(A,1-k,B,k,0)

def palavras(txt, a, b, stt):
    """início de cada palavra dentro do bloco: STT quando casa, senão proporcional ao tamanho. 'R$ 360' é uma unidade."""
    ps = re.findall(r"R\$ \S+|\S+", txt); tot = sum(len(norm(p))+1.5 for p in ps); t = a; out = []
    for i, p in enumerate(ps):
        c = [w["start"] for w in stt if norm(w["text"]) == norm(p) and max(a,out[-1][1]+.06 if out else a) <= w["start"] < b-.04] if i else []
        out.append((p, a if not i else (c[0] if c else max(t,out[-1][1]+.06)))); t = out[-1][1]+(b-a)*(len(norm(p))+1.5)/tot
    return out

_Q = None
def _qi(i): return _Q(i)

def main():
    global FAM
    ap = argparse.ArgumentParser(); ap.add_argument("wd"); ap.add_argument("cfg"); ap.add_argument("--quadros"); ap.add_argument("--fonte",default="montserrat"); ap.add_argument("--saida"); ap.add_argument("--capa",action="store_true")
    o = ap.parse_args(); FAM = o.fonte; wd = o.wd; c = json.load(open(o.cfg)); k = c["id"]; tmp = f"{wd}/tmp_{k}"; os.makedirs(tmp,exist_ok=True)
    cur, segs, t = c["a"], [], 0.
    em = emendas(f"{wd}/{c['bruto']}",c["crop_x"],c["pausas"]); print("emendas (dif, sai, volta):",[tuple(round(float(v),2) for v in e) for e in em])
    for p, q in [(e[1],e[2]) for e in em]+[(c["b"],None)]:
        n = round((p-cur)*FPS); segs.append(dict(a=cur,n=n,o=t)); t += n/FPS; cur = q
    ts = t; dur = ts+c["hold"]; nfr = round(dur*FPS)
    def m(x):
        for s in segs:
            if x < s["a"]: return s["o"]
            if x <= s["a"]+s["n"]/FPS: return s["o"]+x-s["a"]
        return ts
    stt = json.load(open(f"{wd}/{c['stt']}")); stt = stt["words"] if isinstance(stt,dict) else stt
    leg = []
    for i,(a,b,x) in enumerate(c["legendas"]):
        ps = palavras(x,a,b,stt); leg.append(dict(a=0. if i==0 else m(a), b=min(m(b),ts), txt=x, ps=[(p,m(s)) for p,s in ps]))
    for g,h in zip(leg,leg[1:]):
        if h["a"]-g["b"] < .35: g["b"] = h["a"]            # sem piscar entre blocos colados
    fonte_v = f"{wd}/{c['bruto']}"; out = f"{wd}/finais/{o.saida or c['nome']+'.mp4'}"
    sh = lambda x: subprocess.run(x,check=True)
    if not o.quadros and not o.capa:
        assert not os.path.exists(out), "não sobrescreve"
        fc = [f"[0:a]aresample=48000,atrim={s['a']:.4f}:{s['a']+s['n']/FPS:.4f},asetpts=N/SR/TB,afade=t=in:d=0.008,afade=t=out:st={s['n']/FPS-.012:.4f}:d=0.012[a{i}]" for i,s in enumerate(segs)]
        p,q = c["amb"]; am = q-p; nl = int(c["hold"]/am)+2
        fc.append(f"[0:a]aresample=48000,atrim={p}:{q},asetpts=N/SR/TB,asplit=2[u][v0];[v0]areverse[v];[u][v]concat=n=2:v=0:a=1,aloop=loop={nl}:size={int(2*am*48000)},atrim=0:{c['hold']},afade=t=out:st={c['hold']-.1}:d=0.1[amb]")
        fc.append("".join(f"[a{i}]" for i in range(len(segs)))+f"[amb]concat=n={len(segs)+1}:v=0:a=1,highpass=f=70,acompressor=threshold=-18dB:ratio=3:attack=10:release=120[o]")
        sh(["ffmpeg","-v","error","-y","-i",fonte_v,"-filter_complex",";".join(fc),"-map","[o]","-ar","48000","-ac","2",f"{tmp}/mix.wav"])
        r = subprocess.run(["ffmpeg","-hide_banner","-i",f"{tmp}/mix.wav","-af","loudnorm=I=-14:TP=-2:LRA=11:print_format=json","-f","null","-"],capture_output=True,text=True).stderr
        g = -14-float(json.loads(r[r.rindex("{"):r.rindex("}")+1])["input_i"])
        sh(["ffmpeg","-v","error","-y","-i",f"{tmp}/mix.wav","-af",f"volume={g:.2f}dB,aresample=192000,alimiter=limit=0.80:level=disabled:attack=3:release=60,aresample=48000,apad=pad_dur=0.1",f"{tmp}/audio.wav"])
    x0 = c["crop_x"]; raw = subprocess.run(["ffmpeg","-v","error","-i",fonte_v,"-vf",f"fps={FPS},format=rgb24,crop=406:720:{x0}:0","-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True,check=True).stdout
    F = np.frombuffer(raw,np.uint8).reshape(-1,720,406,3); src = lambda x: F[min(len(F)-1,int(round(x*FPS)))]
    if c.get("crops"):                                             # [[ini, fim, crop_x]]: plano de corte com o rosto em outro lugar
        F = F.copy()
        for a_,b_,x_ in c["crops"]:
            i_, n_ = round(a_*FPS), round(b_*FPS)-round(a_*FPS)
            r_ = subprocess.run(["ffmpeg","-v","error","-i",fonte_v,"-vf",f"fps={FPS},format=rgb24,crop=406:720:{x_}:0,select='between(n,{i_},{i_+n_-1})'","-vsync","0","-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True,check=True).stdout
            F[i_:i_+n_] = np.frombuffer(r_,np.uint8).reshape(-1,720,406,3)
    fim_src = segs[-1]["a"]+(segs[-1]["n"]-1)/FPS
    # sombreado sutil em cima e embaixo só pra texto/recorte lerem
    y = np.arange(H,dtype=np.float32); sb = 1-.34*np.clip((520-y)/520,0,1)-.42*np.clip((y-1080)/600,0,1); sb = sb[:,None,None]
    esc = c.get("escala",1.28); P = poses(f"{wd}/{c['folha']}",esc)
    rs = [(n, 0. if x is None else m(x) if x >= 0 else ts) for n,x in c["reacts"]]
    col = lambda ls, ds: [[(p, AM if norm(p) in ds else BR) for p in re.findall(r"R\$ \S+|\S+",l)] for l in ls]
    hs = [(texto(col(h["linhas"],{norm(x) for x in h["destaque"]}),h.get("tam",88)), 0. if h["t"] is None else (ts+.05 if h["t"]=="fim" else m(h["t"])), h.get("dura",3.6)) for h in c["headlines"]]
    ics = [(icone(n),m(x)) for n,x in c.get("icones",[])]
    cred = texto([[(c["credito"],(255,255,255,235))]],25,peso=800,contorno=.09,align="e"); mar = texto([[("@conquiste.independencia",(255,255,255,235))]],25,peso=800,contorno=.09,align="e")
    cs = c.get("leg_tam",86)
    @lru_cache(256)
    def leg_im(i, at): return texto([[(p, AM if j==at else BR) for j,(p,_) in enumerate(leg[i]["ps"])]],cs,maxpx=860)
    def quadro(t, limpo=False):
        if t < ts-1e-6:
            i = max(j for j,s in enumerate(segs) if t >= s["o"]-1e-6); s = segs[i]; d = t-s["o"]; im = src(s["a"]+d)
            if i and d < 6/FPS:
                pv = segs[i-1]; kk = ez((d*FPS+1)/7); im = morfa(src(pv["a"]+(pv["n"]-1)/FPS),im,kk)
            z = 1.
        else: im = src(fim_src); z = 1+.05*ez((t-ts)/c["hold"])
        big = cv2.resize(im,(1083,H),interpolation=cv2.INTER_LANCZOS4)[:,1:1081].astype(np.float32)
        big += .55*(big-cv2.GaussianBlur(big,(0,0),2.2))         # nitidez leve: a fonte é 720p
        if z != 1: M = cv2.getRotationMatrix2D((540,800),0,z); big = cv2.warpAffine(big,M,(W,H),flags=cv2.INTER_LINEAR)
        big = big*sb*(1-.12*ez((t-ts)/.3) if t >= ts else 1)
        # Vitinho: sai descendo, entra subindo
        i = max(j for j,r in enumerate(rs) if t >= r[1]-.24*(j>0)-1e-6); n, t0 = rs[i]; d = t-t0
        if i and d < 0: n, tp = rs[i-1]; dn = ez((d+.24)/.24); d = t-tp
        elif i: dn = 1-ez(d/.34)
        else: dn = 0.
        p = P[n]; g = gesto(n,max(0,d-.15 if i else d)); p = deforma(p,esc,dx=9*np.sin(2*np.pi*t/3.4),resp=5*np.sin(2*np.pi*t/2.6),**g)
        yy = int(round(c.get("topo",1245)-35*esc+dn*(H-c.get("topo",1245)+60))); xx = c.get("x",{}).get(n,{"chocado":-60,"concordando":-120,"rindo":-60,"apontando":-15}.get(n,-10))
        h_ = min(p.shape[0],H-yy); 
        if h_ > 0:
            l = max(0,-xx); q = p[:h_,l:]; X = max(0,xx); a = q[...,3:]/255
            sm = cv2.GaussianBlur(cv2.copyMakeBorder(q[...,3],0,0,0,40,cv2.BORDER_CONSTANT),(0,0),16)/255*.55   # sombra de recorte
            r = big[yy:yy+h_,X:X+sm.shape[1]]; r *= 1-sm[:,:r.shape[1],None]
            r = big[yy:yy+h_,X:X+q.shape[1]]; r *= 1-a; r += q[...,:3]
        fr = Image.fromarray(big.clip(0,255).astype(np.uint8)).convert("RGBA")
        if limpo: return fr
        cola(fr,mar,930-mar.width+36,1500-36,anc="e"); cola(fr,cred,930-cred.width+36,1536-36,anc="e")
        for im_,a,dd in hs:
            if a <= t < a+dd:
                e = 1. if a == 0 else ez((t-a)/.34); s_ = ez((a+dd-t)/.3) if a+dd < dur-.1 else 1.
                cola(fr,im_,540,c.get("head_y",170)-36-70*(1-e)-50*(1-s_),e*s_,.9+.1*e,"t")
        for im_,a in ics:
            if a-.05 <= t < a+1.9: e = ez((t-a+.05)/.32)*ez((a+1.9-t)/.3); cola(fr,im_,800,1372+60*(1-e),e,.7+.3*e)
        for j,b in enumerate(leg):
            if b["a"]-1e-6 <= t < b["b"]-1e-6:
                at = max(q for q,(_,s0) in enumerate(b["ps"]) if q == 0 or t >= s0-.03); e = 1. if j == 0 else ez((t-b["a"]+1/FPS)/.13)
                cola(fr,leg_im(j,at),CX_LEG,c.get("leg_y",LEG_Y)+14*(1-e),.55+.45*e,.92+.08*e)
        return fr.convert("RGB")
    log = dict(id=k,duracao=round(nfr/FPS,3),fala=[0,round(ts,2)],fecho=[round(ts,2),round(dur,2)],crop=[406,720,x0,0],reacts=[(n,round(x,2)) for n,x in rs],headlines=[round(h[1],2) for h in hs],icones=[round(a,2) for _,a in ics],emendas=[float(e[0]) for e in em],pontos_de_emenda=[round(s_['o'],2) for s_ in segs[1:]],legendas=[(round(g["a"],2),round(g["b"],2),g["txt"],[round(s,2) for _,s in g["ps"]]) for g in leg])
    json.dump(log,open(f"{tmp}/log_tela_cheia.json","w"),ensure_ascii=False,indent=1)
    if o.quadros:
        ims = [quadro(float(x) if float(x) >= 0 else dur+float(x)) for x in o.quadros.split(",")]
        S = Image.new("RGB",(405*len(ims),720)); [S.paste(q.resize((405,720),Image.LANCZOS),(405*i,0)) for i,q in enumerate(ims)]; S.save(f"{wd}/chk/tc_{k}_{FAM}.jpg",quality=90)
        print({x:log[x] for x in ("duracao","reacts","headlines","icones")}); return
    pr = subprocess.Popen(["ffmpeg","-v","error","-n","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-framerate",str(FPS),"-i","-","-i",f"{tmp}/audio.wav","-map","0:v","-map","1:a","-c:v","libx264","-threads","2","-profile:v","high","-level","4.1","-pix_fmt","yuv420p","-crf","17","-preset","medium","-c:a","aac","-b:a","192k","-frames:v",str(nfr),"-t",f"{nfr/FPS:.4f}","-movflags","+faststart",out],stdin=subprocess.PIPE)
    global _Q; _Q = lambda i: quadro(i/FPS).tobytes(); cv2.setNumThreads(1)
    with mp.get_context("fork").Pool(max(1,(os.cpu_count() or 2)-1)) as pool:   # quadros em paralelo, gravados em ordem
        for b0 in range(0,nfr,60):
            for q in pool.map(_qi,range(b0,min(nfr,b0+60)),chunksize=4): pr.stdin.write(q)
    pr.stdin.close(); assert pr.wait() == 0; print(out,log["duracao"])
if __name__ == "__main__": main()
