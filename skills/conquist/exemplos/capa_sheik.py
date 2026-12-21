import os,sys
sys.path.insert(0,__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)),"..","scripts"))
import v4
from PIL import Image, ImageDraw
base=Image.open(sys.argv[1]).convert("RGBA")
FUNDO=(11,18,32,232)
def card(linhas,size,cores,pad=30):
    f=v4.fonte(size,900); lh=int(size*1.25); asc=f.getbbox("ÂÉR$")[1]
    w=int(max(v4.largura(l,f) for l in linhas))+2*pad; h=int(lh*(len(linhas)-1)+(f.getbbox("R$0,9SH")[3]-asc))+2*pad
    im=Image.new("RGBA",(w,h),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.rounded_rectangle([0,0,w-1,h-1],radius=30,fill=FUNDO); y=pad-asc
    for l,c in zip(linhas,cores):
        x=(w-v4.largura(l,f))/2
        for ch in l:
            d.text((x,y),ch,font=f,fill=v4.cor(c),stroke_width=6,stroke_fill=(0,0,0,255)); x+=f.getlength(ch)+v4.TRACK*size
        y+=lh
    return im
t=card(["SHEIK","DE SEXTA"],132,["branco","amarelo"])
v=card(["-R$250"],170,["alerta"])
def put(im,cx,top):
    cx=min(cx,918-im.width/2); cx=max(cx,64+im.width/2)
    base.alpha_composite(im,(int(cx-im.width/2),int(top)))
put(t,540,880); put(v,540,880+t.height+28)
print("titulo",t.size,"valor",v.size,"fim y",880+t.height+28+v.height)
base.convert("RGB").save(sys.argv[2])
