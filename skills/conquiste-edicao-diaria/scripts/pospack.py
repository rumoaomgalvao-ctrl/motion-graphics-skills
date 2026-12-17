"""Pacote de pós-produção do dia: SRT, transcrição, áudio master, timeline de palavras,
STT bruto, spec/elementos, QA, layout e snapshot do pipeline.
Uso: pospack.py <workdir> [saida]   (padrão: <workdir>/pos-producao)
Depois escreva <saida>/LEIA-ME.md (status, errata, pendências) e zipe:
  cd <workdir> && zip -qr -9 pos-producao_<data>.zip pos-producao
"""
import json, os, shutil, subprocess, sys
W = sys.argv[1]; OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(sys.argv[1], "pos-producao")
SK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = json.load(open(f"{W}/spec.json"))
if os.path.exists(OUT): shutil.rmtree(OUT)
for d in ["legendas-srt","transcricoes","audio-master","timeline-palavras","stt-bruto","spec","qa","layout","pipeline"]:
    os.makedirs(f"{OUT}/{d}")
def ts(t):
    ms=int(round(t*1000)); h,ms=divmod(ms,3600000); m,ms=divmod(ms,60000); s,ms=divmod(ms,1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"
for r in spec["reels"]:
    rid=r["id"]; cor=r.get("correcoes") or {}
    pw=json.load(open(f"{W}/base/{rid}_palavras.json"))["palavras"]
    ws=[dict(p, text=" ".join(cor.get(x,x) for x in p["text"].split())) for p in pw]
    frases=[]; cur=[]
    for p in ws:
        if cur and p["start"]-cur[-1]["end"]>0.45: frases.append(cur); cur=[]
        cur.append(p)
        if p["text"][-1:] in ".?!,": frases.append(cur); cur=[]
    if cur: frases.append(cur)
    blocks=[]
    def split(b):
        if len(" ".join(c["text"] for c in b))<=32 or len(b)<2: blocks.append(b); return
        tot=len(" ".join(c["text"] for c in b)); best=1; bd=9e9
        for k in range(1,len(b)):
            d=abs(len(" ".join(c["text"] for c in b[:k]))-tot/2)
            if d<bd: bd=d; best=k
        split(b[:best]); split(b[best:])
    for fr in frases: split(fr)
    with open(f"{OUT}/legendas-srt/{rid}.srt","w") as f:
        for n,b in enumerate(blocks,1):
            fim=b[-1]['end']+0.15
            if n<len(blocks): fim=min(fim, blocks[n][0]['start']-0.02)
            f.write(f"{n}\n{ts(b[0]['start'])} --> {ts(fim)}\n{' '.join(c['text'] for c in b)}\n\n")
    open(f"{OUT}/transcricoes/{rid}.txt","w").write(" ".join(p["text"] for p in ws)+"\n")
    shutil.copy(f"{W}/base/{rid}_palavras.json", f"{OUT}/timeline-palavras/")
    subprocess.run(["ffmpeg","-v","error","-y","-i",f"{W}/finais/{rid}_final.mp4","-vn","-c:a","copy",f"{OUT}/audio-master/{rid}.m4a"],check=True)
    if os.path.exists(f"{W}/layout/{rid}.jpg"):
        shutil.copy(f"{W}/layout/{rid}.jpg", f"{OUT}/layout/{rid}_safezones.jpg")
for f in os.listdir(f"{W}/stt"):
    if f.endswith(".json"): shutil.copy(f"{W}/stt/{f}", f"{OUT}/stt-bruto/")
shutil.copy(f"{W}/spec.json", f"{OUT}/spec/spec.json")
for f in os.listdir(W):
    if f.startswith("elementos") and f.endswith(".py"): shutil.copy(f"{W}/{f}", f"{OUT}/spec/")
shutil.copy(f"{W}/qa/qa-tecnico.json", f"{OUT}/qa/")
shutil.copy(f"{W}/relatorio-qa.md", f"{OUT}/qa/")
shutil.copy(f"{W}/legendas-de-post.md", OUT)
for f in os.listdir(f"{SK}/scripts"):
    if os.path.isfile(f"{SK}/scripts/{f}"): shutil.copy(f"{SK}/scripts/{f}", f"{OUT}/pipeline/")
shutil.copy(f"{SK}/SKILL.md", f"{OUT}/pipeline/"); shutil.copy(f"{SK}/LICOES.md", f"{OUT}/pipeline/")
print("pacote em", OUT)
