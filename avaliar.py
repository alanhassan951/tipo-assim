import numpy as np, gerar_catalogo as G
filmes=G.detalhar(G.listar(1000,200)); art=G.ler_artigos(filmes); F,_=G.montar(filmes,art)
g=lambda f:", ".join(f["generos"]); P="title: none | text: "; mem={}
def emb(ts):
    novos=[t for t in dict.fromkeys(ts) if t not in mem]
    if novos: mem.update(zip(novos,G.vetorizar(novos)))
    return np.array([mem[t] for t in ts])
base=[P+f"{g(f)}. {f['sinopse']}" for f in F]; c=lambda f:f.get("clima")
A=emb(base); B=emb([P+f"{g(f)}. {c(f)} {f['sinopse']}" if c(f) else b for f,b in zip(F,base)])
C=emb([P+f"{g(f)}. {c(f)} {G.trecho(f['sinopse'],80,200)}" if c(f) else b for f,b in zip(F,base)])
K=emb([P+f"{g(f)}. {c(f)}" if c(f) else b for f,b in zip(F,base)]); D=A+K; D/=np.linalg.norm(D,axis=1,keepdims=True)
Q=["algo leve para ver com a família","máquinas que desenvolvem sentimentos","quero chorar hoje","gente comum contra os poderosos","superar o fim de um namoro","filme de susto para não dormir","rir muito com os amigos","perdido no espaço","romance fofo para ver a dois","soldados tentando sobreviver","ditadura militar no Brasil","animal perdido tentando voltar para casa","vida na prisão","ambição e dinheiro que destroem a pessoa","final surpreendente que muda tudo","história real inspiradora"]
q=emb(["task: search result | query: "+x for x in Q])
print("=== total",len(F),"clima",sum(1 for f in F if c(f)))
for n,v in [("A sem clima",A),("B clima+sinopse",B),("C clima+curta",C),("D media",D)]:
    print("=== "+n)
    for i,x in enumerate(Q):
        o=np.argsort(-(v@q[i]))[:8]; print(f"@ {x}: "+"; ".join(("*" if not c(F[k]) and F[k].get("propria") else "+" if c(F[k]) else "")+F[k]["titulo"][:34] for k in o))
w=[f for f in F if not f.get("propria")]
print("=== estranhas"); 
for f in w:
    if len(f["sinopse"])<100 or G.re.search(r"dirigid|estrelad|é um filme|[\[\]{}]|\b(Sr|Dr)\.$",f["sinopse"]): print("@",f["titulo"],"|",f["sinopse"][:150])
print("=== titulos"); print("@","; ".join(f["titulo"] for f in w if not c(f)))
