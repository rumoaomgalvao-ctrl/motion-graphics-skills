import json
spec=json.load(open("spec.json"))
R={r["id"]:r for r in spec["reels"]}
LEG=lambda t0, t1="fim", y=1300: {"tipo":"legenda","t0":t0,"t1":t1,"x":520,"y":y,"tam":60,"z":5}
def HOOK(txt,hl,t1,y=1300,t0=0,shake=True,tam=80):
    return {"tipo":"hook","texto":txt,"destaque":hl,"t0":t0,"t1":t1,"x":540,"y":y,"tam":tam,"in":"pop","shake":shake,"z":6,"larg":900}
def CTA(txt,t0,seta="LINK NA BIO",y=1440,cor="verde",pulse=2):
    e=[{"tipo":"botao","texto":txt,"icone":"play","fundo":cor,"tam":52,"t0":t0,"x":540,"y":y,"pulse":pulse,"in":"pop","esconde_legenda":False,"z":7,"larg":820}]
    if seta: e.append({"tipo":"seta","texto":seta,"t0":t0+"+0.25" if isinstance(t0,str) else t0+0.25,"x":540,"y":y+92,"tam":42,"tam_seta":56,"in":"slide_u","z":7})
    return e

R["01_choque-de-realidade"]["elementos"]=[
 HOOK("SEU DINHEIRO\nNÃO SUMIU",["SUMIU"],"w:ele-0.05"),
 LEG("w:ele"),
 {"tipo":"pill","texto":"DELIVERY","fundo":"vermelho","tam":40,"t0":"w:delivery","t1":"w:você","x":900,"y":740,"in":"pop","z":4},
 {"tipo":"pill","texto":"ROLÊ","fundo":"vermelho","tam":40,"t0":"w:rolê","t1":"w:você","x":900,"y":830,"in":"pop","z":4},
 {"tipo":"pill","texto":"TÊNIS","fundo":"vermelho","tam":40,"t0":"w:tênis","t1":"w:você","x":900,"y":920,"in":"pop","z":4},
 {"tipo":"balao","pensamento":True,"texto":"PRISÃO PARCELADA?","tam":44,"larg":300,"cauda":"baixo-esq","t0":"w:prisão","t1":"w:calculadora","x":880,"y":400,"in":"slide_r","z":4},
 {"tipo":"barra","texto":"PRONTIDÃO PRA SAIR","cor":"verde","t0":"w:parcelada","t1":"w:no","x":540,"y":1110,"larg":600,"enche":1.8,"z":4},
 *CTA("CALCULADORA DE PRONTIDÃO","w:no-0.1"),
]
R["02_antes-vs-depois"]["elementos"]=[
 {"tipo":"tarja","texto":"ANTES","fundo":"vermelho","tam":64,"t0":0.05,"t1":"w:depois-0.3","x":250,"y":330,"in":"slide_l","out":"slide_l","z":6},
 HOOK("PEDIR LICENÇA",["LICENÇA"],"w:antes-0.05",y=1300,shake=False),
 {"tipo":"relogio","texto":"23:47","tam":130,"tam_texto":56,"t0":0.4,"t1":2.9,"x":860,"y":620,"in":"pop","wobble":True,"z":4},
 LEG("w:antes"),
 {"tipo":"tarja","texto":"DEPOIS","fundo":"verde","tam":64,"t0":"w:depois","t1":"w:calculadora","x":830,"y":330,"in":"slide_r","out":"slide_r","z":6},
 {"tipo":"hook","texto":"CHAVE NA MÃO","destaque":["CHAVE"],"t0":"w:depois","t1":"w:chave","x":540,"y":1300,"tam":76,"in":"pop","esconde_legenda":True,"z":6},
 {"tipo":"chave","tam":170,"t0":"w:chave","t1":"w:reserva","x":170,"y":700,"in":"pop","z":4},
 {"tipo":"barra","texto":"RESERVA + PRAZO","cor":"verde","t0":"w:reserva","t1":"w:calculadora+0.4","x":540,"y":1110,"larg":600,"enche":0.9,"z":4},
 *CTA("DESCOBRE SEU PRAZO","w:calculadora+0.1"),
]
R["03_alerta-de-cilada"]["elementos"]=[
 HOOK("ALUGUEL NÃO CUSTA\nSÓ O ALUGUEL",["SÓ"],"w:aluguel-0.05",y=1060),
 LEG("w:aluguel"),
 {"tipo":"placar","t0":"w:aluguel","t1":"w:a","x":860,"y":580,"larg":330,"tam":40,
  "itens":[{"texto":"1 ALUGUEL","t":"w:aluguel"},{"texto":"2 CAUÇÃO","t":"w:caução"},{"texto":"3 MUDANÇA","t":"w:mudança"},{"texto":"4 ENXOVAL + COLCHÃO","t":"w:enxoval"}],
  "final":{"texto":"RESERVA INTEIRA","t":"w:colchão:fim"},"in":"fade","z":4},
 {"tipo":"selo","texto":"CILADA NA ASSINATURA","tam":40,"larg":300,"fundo":"vermelho","rot":8,"t0":"w:colchão:fim","t1":"w:inteira","x":225,"y":380,"in":"stamp","wobble":True,"z":4},
 {"tipo":"pill","texto":"RESERVA INTEIRA","fundo":"verde","tam":48,"t0":"w:reserva","t1":"fim","x":540,"y":1110,"in":"pop","z":4},
 *CTA("VEJA A RESERVA INTEIRA","w:inteira"),
]
R["04_micro-cenario-de-decisao"]["elementos"]=[
 {"tipo":"tarja","texto":"A  FESTA HOJE","fundo":"roxo","tam":50,"t0":0.1,"t1":"w:parar","x":280,"y":1050,"in":"slide_l","murcha_em":"w:parar","z":5},
 {"tipo":"tarja","texto":"B  CHAVE EM 6 MESES","fundo":"verde","tam":50,"t0":0.25,"t1":"w:corta","x":700,"y":1170,"in":"slide_r","z":5},
 {"tipo":"hook","texto":"OU?","t0":0.4,"t1":"w:meses:fim","x":540,"y":1300,"tam":84,"in":"pop","shake":True,"z":6},
 {"tipo":"xis","tam":230,"t0":"w:meses:fim","t1":5.5,"x":200,"y":1560,"in":"stamp","z":4},
 LEG("w:não","w:corta-0.05"),
 {"tipo":"selo","texto":"ESCOLHA B","fundo":"verde","tam":48,"rot":-6,"t0":"w:festa#2","t1":"w:corta","x":860,"y":1060,"in":"stamp","z":7},
 {"tipo":"barra","texto":"PRONTIDÃO","cor":"verde","tam":40,"t0":"w:corta","t1":"fim","x":220,"y":380,"larg":320,"alt":50,"enche":1.6,"z":4},
 *CTA("TESTA SUA PRONTIDÃO NO LINK","w:faz"),
]
R["05_microdrama-familiar"]["elementos"]=[
 HOOK("VOCÊ CONTARIA\nPRA SUA MÃE?",["MÃE?"],"w:você:fim",y=1080),
 {"tipo":"balao","pensamento":True,"texto":"TÔ JUNTANDO PRA SAIR...","tam":42,"larg":300,"cauda":"baixo-esq","t0":0.15,"t1":1.75,"riscar_em":1.15,"x":830,"y":330,"in":"pop","out":"slide_r","dur_out":0.3,"z":4},
 LEG("w:contaria"),
 {"tipo":"botao","texto":"SEGREDO","fundo":"preto","cor_texto":"amarelo","borda":"amarelo","borda_w":5,"tam":42,"t0":"w:segredo","t1":"w:comenta","x":200,"y":560,"in":"pop","pulsos_em":["w:segredo+0.2","w:comenta-0.6"],"z":5},
 {"tipo":"botao","texto":"CONVERSA","fundo":"verde","tam":42,"t0":"w:conversa","t1":"w:comenta","x":880,"y":560,"in":"pop","pulsos_em":["w:conversa+0.3","w:comenta-0.3"],"z":5},
 {"tipo":"tarja","texto":"COMENTA: SEGREDO OU CONVERSA?","fundo":"amarelo","cor_texto":"preto","tam":52,"larg":760,"t0":"w:comenta","t1":"fim","x":540,"y":1200,"in":"pop","esconde_legenda":True,"z":6},
 {"tipo":"botao","texto":"FAZ SUA CONTA NO LINK","icone":"play","fundo":"verde","tam":40,"t0":"w:faz","t1":"fim","x":540,"y":1420,"in":"pop","pulse":1,"z":7},
 {"tipo":"seta","texto":"COMENTÁRIOS / LINK NA BIO","t0":"w:faz+0.2","t1":"fim","x":540,"y":1515,"tam":34,"tam_seta":50,"in":"slide_u","z":7},
]
R["06_novelinha-objeto-vilao"]["hold"]=0.8
R["06_novelinha-objeto-vilao"]["elementos"]=[
 HOOK("O TÊNIS VILÃO\nATACA DE NOVO",["VILÃO"],"w:agora:fim",y=1340),
 LEG("w:hoje"),
 {"tipo":"selo","texto":"VILÃO DERROTADO","fundo":"verde","tam":46,"larg":320,"rot":-10,"t0":"w:vilão","t1":"w:continua","x":250,"y":950,"in":"stamp","z":4},
 {"tipo":"tarja","texto":"CONTINUA...","fundo":"preto","cor_texto":"amarelo","tam":76,"t0":"w:continua","t1":"fim","x":540,"y":1230,"in":"pop","esconde_legenda":True,"z":6},
 *CTA("CALCULADORA NO LINK","w:continua+0.15"),
]
R["07_desmontando-a-independencia"]["elementos"]=[
 HOOK("O QUE CUSTA\nMORAR SOZINHO?",["CUSTA"],"w:vamos-0.05",y=1340),
 LEG("w:vamos"),
 *[{"tipo":"seta","dir":"direita","t0":f"w:desmontar+{0.25+i*0.3:.2f}","t1":"w:aluguel","x":560,"y":y,"tam_seta":70,"in":"pop","z":4} for i,y in enumerate([480,820,1160])],
 {"tipo":"placar","check":True,"t0":"w:aluguel","t1":"w:calculadora","x":830,"y":500,"larg":340,"tam":42,"fundo":"card_preto",
  "itens":[{"texto":"ALUGUEL","t":"w:aluguel"},{"texto":"CONTAS","t":"w:contas"},{"texto":"MERCADO","t":"w:mercado"},{"texto":"RESERVA","t":"w:reserva"}],"in":"fade","z":4},
 *CTA("A CALCULADORA SOMA TUDO","w:calculadora"),
]
CAPAS={"01":(0.0,"SEU DINHEIRO NÃO SUMIU",["SUMIU"]),"02":(4.6,"ANTES: PEDIR LICENÇA\nDEPOIS: CHAVE NA MÃO",["CHAVE"]),
"03":(2.4,"ALUGUEL NÃO CUSTA SÓ O ALUGUEL",["SÓ"]),"04":(1.2,"FESTA HOJE OU CHAVE EM 6 MESES?",["CHAVE"]),
"05":(4.2,"VOCÊ CONTARIA PRA SUA MÃE?",["MÃE?"]),"06":(4.0,"O TÊNIS VILÃO ATACA DE NOVO",["VILÃO"]),"07":(4.5,"O QUE CUSTA MORAR SOZINHO?",["CUSTA"])}
for r in spec["reels"]:
    t,ti,hl=CAPAS[r["id"][:2]]; r["capa"]={"t":t,"titulo":ti,"destaque":hl,"y":1300}
R["04_micro-cenario-de-decisao"]["pendente"]="AUDIO: cena 2 ainda diz 'Corta sessenta por cento e faz a conta no link'. Regenerar cena ou trocar audio (ElevenLabs) por: 'Não é nunca sair. É parar de escolher a festa toda vez. Testa sua prontidão no link.'"
spec["proibidos"]=["60%","60 %","sessenta por cento","corta 60","corte de 60","comente teste"]
json.dump(spec,open("spec.json","w"),ensure_ascii=False,indent=1)
