# Tipo Assim

Busca de filmes por significado, em português. O site roda inteiro no navegador, sem servidor nem chave.

O repositório já traz 109 filmes em `filmes.js`, e o site funciona assim. O passo 1 troca essa lista por um catálogo de até 3 mil.

## 1. Gerar o catálogo (uma vez, no seu computador)
Precisa de Python 3.10 ou mais novo. Com todos os arquivos na mesma pasta:

    pip install -r requirements.txt
    python gerar_catalogo.py --total 100
    python gerar_catalogo.py

O primeiro `gerar_catalogo.py` é um teste rápido. O segundo busca cerca de 3 mil filmes e pode levar perto de uma hora.
Se parar no meio, rode de novo: ele continua de onde estava. No fim, aparecem `filmes.js` e `vetores.js`.

## 2. Testar
Abra o `index.html` no Chrome ou no Edge, com internet.

## 3. Publicar no GitHub Pages
1. Depois de gerar o catálogo, envie `filmes.js` e `vetores.js` em **Add file > Upload files**.
2. Em **Settings > Pages**, escolha **Deploy from a branch**, branch `main`, pasta `/ (root)`, e salve.

No plano gratuito do GitHub, o Pages exige repositório público. A pasta `cache` não precisa ir para o GitHub.

## Suas próprias sinopses
Ficam em `meus_filmes.json` e têm prioridade sobre as da Wikipédia. Depois de mudar, rode o script de novo.
Não edite `filmes.js` à mão: os vetores deixam de combinar e o navegador recalcula tudo, o que é lento.

## Fontes e licenças
- Wikidata: CC0
- Trechos de enredo: Wikipédia em português, CC BY-SA 4.0. O rodapé e os links de cada filme dão o crédito; mantenha os dois.
- IMDb: só o link. Nenhum dado do IMDb é usado.
- Modelo: `intfloat/multilingual-e5-small` (MIT), na versão `Xenova/multilingual-e5-small`
- Transformers.js (Apache 2.0). Fontes League Gothic e Familjen Grotesk (SIL OFL)
