import sys, numpy as np, gerar_catalogo as G
TOM={"Animação":"para crianças e para ver com a família","Família":"leve, para ver com a família","Comédia":"engraçado e leve, para rir","Terror":"assustador, dá medo","Suspense":"tenso","Romance":"história de amor, romântico","Drama":"sério e emocionante","Guerra":"pesado, sobre guerra","Ação":"agitado, cheio de ação","Aventura":"aventura empolgante","Musical":"com músicas e canções","Ficção científica":"futuro e tecnologia","Fantasia":"magia e mundos fantásticos","Crime":"violento, sobre crime","História":"baseado em fatos históricos","Faroeste":"velho oeste","Documentário":"história real"}
filmes=G.detalhar(G.listar(300,60)); art=G.ler_artigos(filmes); F,T=G.montar(filmes,art)
tom=lambda f:"; ".join(TOM[g] for g in f["generos"] if g in TOM)
P="title: none | text: "
g=lambda f:", ".join(f["generos"])
V={"atual":T,
 "trecho":[P+f"{g(f)}. {f['sinopse']}" for f in F],
 "atual+tom":[t if f.get("propria") else P+f"{g(f)}. {tom(f)}. "+t[len(P)+len(g(f))+2:] for f,t in zip(F,T)],
 "trecho+tom":[P+f"{g(f)}. {f['sinopse']}"+("" if f.get("propria") else f" Clima: {tom(f)}.") for f in F]}
Q=["algo leve para ver com a família","máquinas que desenvolvem sentimentos","quero chorar hoje","gente comum contra os poderosos","superar o fim de um namoro","filme de susto para não dormir","rir muito com os amigos","perdido no espaço","romance fofo para ver a dois","soldados tentando sobreviver","ditadura militar no Brasil","animal perdido tentando voltar para casa","vida na prisão","ambição e dinheiro que destroem a pessoa"]
def emb(t): return G.vetorizar(t)
q=emb(["task: search result | query: "+x for x in Q])
for n,t in V.items():
    v=emb(t); print("=== "+n)
    for i,x in enumerate(Q):
        o=np.argsort(-(v@q[i]))[:8]; print(f"@ {x}: "+"; ".join(("*" if F[k].get("propria") else "")+F[k]["titulo"][:38] for k in o))
