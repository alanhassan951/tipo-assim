import json,base64,numpy as np,gerar_catalogo as g
t=open('filmes.js',encoding='utf8').read(); F=json.loads(t[t.index('['):t.rindex(']')+1])
v=json.loads(open('vetores.js').read().split('=',1)[1].strip().rstrip(';')); V=np.frombuffer(base64.b64decode(v['dados']),np.int8).reshape(-1,768)*v['escala']
Q=['algo leve para ver com a família','máquinas que desenvolvem sentimentos','quero chorar hoje','gente comum contra os poderosos','superar o fim de um namoro','comédia para rir muito','terror que dá medo de verdade','filme para assistir a dois','algo inspirador para levantar o astral',
'alpinistas presos numa montanha durante uma nevasca','escritor preso num quarto de hotel mal-assombrado','broche mágico que leva uma garota a um mundo futurista','submarino na segunda guerra','assalto a banco que dá errado','jogador de xadrez','náufrago numa ilha deserta','freira que perde a fé','vida de um pintor famoso','cangaceiros no sertão','viagem no tempo para salvar alguém']
Q+=['filme de chorar','me sinto triste e quero algo reconfortante','filme para ver com a namorada','crianças pequenas em casa num domingo chuvoso','quero rir sem pensar','final que explode a cabeça','superação no esporte']
P=g.vetorizar(['task: search result | query: '+q for q in Q])
C=np.array(['clima' in f or bool(f.get('propria')) for f in F],float)
for q,p in zip(Q,P):
    s=V@p; print('\n###',q)
    for b in (0,.02,.04):
        o=np.argsort(-(s+b*C))[:11]; print(f'  [{b}]',' | '.join(('*' if C[i] else '')+F[i]['titulo'][:26]+f' {s[i]:.2f}' for i in o))
