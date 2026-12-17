# Tipo Assim

Busca de filmes por significado, em português. O site roda inteiro no navegador, sem servidor nem chave.

O repositório já traz 109 filmes, e o site funciona assim. O passo 1 troca essa lista por um catálogo maior.

## 1. Gerar o catálogo
**Pelo GitHub, sem instalar nada:** em **Actions > Gerar catálogo > Run workflow**, informe quantos filmes o catálogo deve ter (`0` usa só os seus; 10000 leva cerca de duas horas). Os arquivos novos são gravados no repositório.

**No seu computador**, com Python 3.10 ou mais novo:

    pip install -r requirements.txt
    python gerar_catalogo.py --total 100     teste rápido
    python gerar_catalogo.py                 cerca de 3 mil filmes
    python gerar_catalogo.py --so-meus       só os de meus_filmes.json

Se parar no meio, rode de novo: ele continua de onde estava. No fim, aparecem `filmes.js` e `vetores.js`.

## 2. Testar
Abra o `index.html` no Chrome ou no Edge, com internet.

## 3. Publicar no GitHub Pages
1. Depois de gerar o catálogo, envie `filmes.js` e `vetores.js` em **Add file > Upload files**.
2. Em **Settings > Pages**, escolha **Deploy from a branch**, branch `main`, pasta `/ (root)`, e salve.

No plano gratuito do GitHub, o Pages exige repositório público. A pasta `cache` não precisa ir para o GitHub.

## Suas próprias sinopses
As frases de clima ("triste e de chorar", "leve para a família") ficam em `climas.json`, pelo código do IMDb. Elas melhoram buscas por clima.

As sinopses ficam em `meus_filmes.json` e têm prioridade sobre as da Wikipédia. Depois de mudar, rode **Actions > Atualizar descrições > Run workflow** ou `python gerar_catalogo.py --so-descricoes`. Leva poucos minutos e recalcula só os filmes alterados.
Não edite `filmes.js` à mão: os vetores deixam de combinar e o navegador recalcula tudo, o que é lento.

## Notas da crítica
Ficam em `notas.js`: Rotten Tomatoes (nota média) e Metacritic, de 0 a 10, lidas do Wikidata. O site mostra a média das duas.
Elas são atualizadas junto com o catálogo. Para atualizar só as notas, rode **Actions > Atualizar notas > Run workflow** ou `python gerar_catalogo.py --so-notas`.

## Fontes e licenças
- Wikidata: CC0 (inclui as notas da crítica)
- Trechos de enredo: Wikipédia em português, CC BY-SA 4.0. O rodapé e os links de cada filme dão o crédito; mantenha os dois.
- IMDb: só o link. Nenhum dado do IMDb é usado.
- Modelo: EmbeddingGemma 300M, do Google, sob os [termos de uso do Gemma](https://ai.google.dev/gemma/terms), na versão `onnx-community/embeddinggemma-300m-ONNX`. O visitante baixa cerca de 310 MB na primeira busca.
- Transformers.js (Apache 2.0). Fontes League Gothic e Familjen Grotesk (SIL OFL)
