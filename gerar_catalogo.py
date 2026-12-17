"""Gera o catálogo do site Tipo Assim com dados abertos.

Fontes: Wikidata (CC0) e Wikipédia em português (CC BY-SA 4.0).
Instalar:  pip install -r requirements.txt
Testar:    python gerar_catalogo.py --total 100
Valer:     python gerar_catalogo.py
Se parar no meio, rode de novo: ele continua de onde estava.
"""
import argparse, base64, html, json, re, sys, time, unicodedata, zlib
from pathlib import Path
from urllib.parse import unquote

import numpy as np
import requests

CONTATO = "https://github.com/alanhassan951"  # a Wikipédia pede um contato de quem usa a API
MODELO = "onnx-community/embeddinggemma-300m-ONNX"  # precisa ser o mesmo do index.html
WIKIDATA = "https://query.wikidata.org/sparql"
WIKIPEDIA = "https://pt.wikipedia.org/w/api.php"
PASTA = Path(__file__).resolve().parent
CACHE = PASTA / "cache"

# Fora do site: cenas eróticas com menor de idade
EXCLUIR = {"Amor Estranho Amor", "Pretty Baby", "Internato de Meninas Virgens", "Du er ikke alene", "Bolero (filme de 1984)"}
# Títulos que chegam quebrados da Wikipédia ou que a regra do "ou" cortaria, por código do IMDb
TITULOS = {"tt1964418": "Tomorrowland: Um Lugar Onde Nada É Impossível",
           "tt1790864": "Maze Runner: Correr ou Morrer", "tt0119164": "Ou Tudo ou Nada",
           "tt1608290": "Zoolander 2", "tt0065687": "Elvis é Assim", "tt10696896": "Stillwater: Em Busca da Verdade",
           "tt0108147": "Mudança de Hábito 2: De Volta ao Convento", "tt0070061": "Amor e Anarquia"}

GENEROS = [
    ("Animação", r"animat|anime"), ("Documentário", r"documentary"), ("Terror", r"horror|slasher"),
    ("Ficção científica", r"science fiction|dystopian|cyberpunk"), ("Fantasia", r"fantasy"),
    ("Faroeste", r"western"), ("Guerra", r"\bwar\b"), ("Musical", r"musical"), ("Crime", r"crime|gangster|heist"),
    ("Suspense", r"thriller|suspense|mystery"), ("Ação", r"action|martial arts"), ("Aventura", r"adventure"),
    ("Comédia", r"comedy"), ("Romance", r"romance|romantic"), ("Família", r"family|children"),
    ("História", r"historical|biograph"), ("Drama", r"drama"),
]

sessao = requests.Session()
sessao.headers["User-Agent"] = f"TipoAssim/1.0 ({CONTATO}) python-requests"


def pedir(url, tentativas=10, **params):
    for n in range(tentativas):
        espera = min(2 ** (n + 1), 60)
        try:
            r = sessao.post(url, data=params, headers={"Accept": "application/json"}, timeout=90)
            if r.status_code == 200:
                dados = r.json()
                if dados.get("error", {}).get("code") not in ("maxlag", "ratelimited"):
                    return dados
            elif r.status_code not in (429, 500, 502, 503, 504):
                r.raise_for_status()
            if r.headers.get("Retry-After", "").isdigit():
                espera = int(r.headers["Retry-After"])
        except (requests.ConnectionError, requests.Timeout, ValueError) as e:
            print(f"\n  falha de rede: {type(e).__name__}")
        if n < tentativas - 1:
            print(f"\n  o servidor pediu calma; nova tentativa em {espera}s")
            time.sleep(espera)
    sys.exit(f"Não consegui falar com {url}. Rode o mesmo comando mais tarde: ele continua de onde parou.")


def sparql(consulta):
    linhas = pedir(WIKIDATA, query=consulta, format="json")["results"]["bindings"]
    return [{k: v["value"] for k, v in l.items()} for l in linhas]


# ---------- 1. Quais filmes ----------
ARTIGO = "?a schema:about ?f; schema:isPartOf <https://pt.wikipedia.org/>."


def listar(total, brasileiros):
    """Popularidade = em quantas línguas o filme tem artigo na Wikipédia."""
    candidatos = total * 2  # boa parte dos artigos não conta o enredo
    minimo = 25 if candidatos <= 5000 else 6 if candidatos <= 20000 else 1
    famosos = sparql(f"""SELECT ?f ?s ?a WHERE {{
        ?f wdt:P31 wd:Q11424; wikibase:sitelinks ?s. FILTER(?s >= {minimo}) {ARTIGO} }}""")
    famosos += sparql(f"""SELECT DISTINCT ?f ?s ?a WHERE {{
        VALUES ?t {{ wd:Q202866 wd:Q93204 wd:Q24869 wd:Q29168811 wd:Q20650540 }}
        ?f wdt:P31 ?t; wikibase:sitelinks ?s. FILTER(?s >= {minimo}) {ARTIGO} }}""")
    nacionais = sparql(f"""SELECT DISTINCT ?f ?s ?a WHERE {{
        VALUES ?t {{ wd:Q11424 wd:Q202866 wd:Q93204 wd:Q24869 wd:Q29168811 wd:Q20650540 }}
        ?f wdt:P31 ?t; wdt:P495 wd:Q155; wikibase:sitelinks ?s. FILTER(?s >= 2) {ARTIGO} }}""")
    chave = lambda x: (-int(x["s"]), x["f"])
    escolhidos = {}
    for x in sorted(nacionais, key=chave)[:brasileiros] + sorted(famosos, key=chave):
        if len(escolhidos) >= candidatos:
            break
        escolhidos.setdefault(x["f"].rsplit("/", 1)[1], x)
    return list(escolhidos)


def detalhar(ids):
    achados = {}
    for i in range(0, len(ids), 100):
        valores = " ".join("wd:" + q for q in ids[i:i + 100])
        for x in sparql(f"""SELECT ?f ?a (SAMPLE(?i) AS ?imdb) (MIN(YEAR(?d)) AS ?ano) (MIN(?d) AS ?estreia)
            (SAMPLE(?br) AS ?tbr) (SAMPLE(?pt) AS ?tpt)
            (GROUP_CONCAT(DISTINCT ?dl; separator="|") AS ?dir)
            (GROUP_CONCAT(DISTINCT ?gl; separator="|") AS ?gen)
            (GROUP_CONCAT(DISTINCT ?cl; separator="|") AS ?pais) WHERE {{
              VALUES ?f {{ {valores} }} {ARTIGO}
              OPTIONAL {{ ?f wdt:P345 ?i }} OPTIONAL {{ ?f wdt:P577 ?d }}
              OPTIONAL {{ ?f rdfs:label ?br FILTER(LANG(?br) = "pt-br") }}
              OPTIONAL {{ ?f rdfs:label ?pt FILTER(LANG(?pt) = "pt") }}
              OPTIONAL {{ ?f wdt:P57 ?di. ?di rdfs:label ?dm FILTER(LANG(?dm) = "mul") }}
              OPTIONAL {{ ?f wdt:P57 ?di. ?di rdfs:label ?de FILTER(LANG(?de) = "en") }}
              BIND(COALESCE(?de, ?dm) AS ?dl)
              OPTIONAL {{ ?f (wdt:P136|wdt:P31)/rdfs:label ?gl FILTER(LANG(?gl) = "en") }}
              OPTIONAL {{ ?f wdt:P495/rdfs:label ?cl FILTER(LANG(?cl) = "pt") }}
            }} GROUP BY ?f ?a"""):
            achados[x["f"].rsplit("/", 1)[1]] = x
        print(f"\r  detalhes: {min(i + 100, len(ids))} de {len(ids)}", end="", flush=True)
        time.sleep(1)
    print()
    return [(q, achados[q]) for q in ids if q in achados]


# ---------- 2. Enredos ----------
def barrado(x, art):
    """Sem ano ou direção, ainda não estreou ou é pornográfico."""
    return bool(not x.get("ano") or not x.get("dir") or art["artigo"] in EXCLUIR or x.get("estreia", "")[:10] > time.strftime("%Y-%m-%d")
            or re.search(r"pornogr", x.get("gen", ""), re.I) or re.search(r"\b(filme|longa|curta)(?: \w+){0,2} pornográfic[oa]\b", art["texto"][:400], re.I))


def serve(x, art):
    if barrado(x, art):
        return False
    intro, enredo = separar(art["texto"])
    return len(enredo) >= 120 or len(historia(intro)) >= 100


def ler_artigos(filmes, total):
    """Lê do mais conhecido para o menos, até juntar o total pedido."""
    CACHE.mkdir(exist_ok=True)
    arquivo, artigos, bons, lidos = CACHE / "artigos.jsonl", {}, 0, []
    if arquivo.exists():
        for linha in arquivo.read_text(encoding="utf8").splitlines():
            try:
                x = json.loads(linha)
                artigos[x["q"]] = x
            except ValueError:
                pass  # linha cortada por uma parada no meio
    with arquivo.open("a", encoding="utf8") as saida:
        saida.write("\n" if artigos else "")
        for n, (q, x) in enumerate(filmes, 1):
            if q not in artigos:
                titulo = unquote(x["a"].split("/wiki/", 1)[1]).replace("_", " ")
                pagina = pedir(WIKIPEDIA, action="query", prop="extracts|revisions", titles=titulo, redirects=1,
                               explaintext=1, exsectionformat="wiki", rvprop="content", rvslots="main",
                               rvsection=0, maxlag=5, format="json", formatversion=2)["query"]["pages"][0]
                rev = pagina.get("revisions") or [{}]
                wiki = rev[0].get("slots", {}).get("main", {}).get("content", "")
                artigos[q] = {"q": q, "artigo": titulo, "texto": pagina.get("extract", ""), "ficha": wiki[:6000]}
                saida.write(json.dumps(artigos[q], ensure_ascii=False) + "\n")
                saida.flush()
                time.sleep(.1)
            lidos.append((q, x))
            bons += serve(x, artigos[q])
            if n % 100 == 0:
                print(f"\r  artigos: {n} lidos, {bons} aproveitados de {total}", end="", flush=True)
            if bons >= total:
                break
    print(f"\n  {len(lidos)} artigos lidos, {bons} com enredo")
    return lidos, artigos


def separar(texto):
    """Devolve (introdução, enredo)."""
    partes = re.split(r"^={2,3}\s*([^=].*?)\s*={2,3}\s*$", texto, flags=re.M)
    enredo = ""
    dentro = False
    for nome, corpo in zip(partes[1::2], partes[2::2]):
        dentro = dentro or bool(re.match(r"(enredo|sinopse|trama|argumento|resumo|premissa|hist[óo]ria$)", nome.lower()))
        if dentro:
            if not corpo.strip():
                continue  # o texto está na subseção seguinte
            enredo = corpo
            break
    enredo = re.sub(r"^=+.*?=+\s*$", "", enredo, flags=re.M)
    junta = lambda s: re.sub(r"\s+", " ", s).strip()
    return junta(partes[0]), junta(enredo)


ABREV = r"\b(Sr|Sra|Srta|Dr|Dra|Prof|Profa|St|Sta|Sto|Jr|Mr|Mrs|Ms|Cap|Cel|Gen|Sgt|Ten|Av|[A-Z])\."


def frases(texto):
    protegido = re.sub(ABREV, "\\1\u2024", texto, flags=re.I)  # não termina frase em "Sr."
    return [f.replace("\u2024", ".") for f in re.split(r"(?<=[.!?…])\s+(?=[A-ZÀ-Ý\"“])", protegido)]


def historia(intro):
    """Sem seção de enredo: aproveita da introdução só o que conta a história."""
    todas = frases(intro)
    for i, f in enumerate(todas):
        if i and re.search(r"\b(conta|narra|segue|acompanha|retrata|mostra|gira em torno|a história|o enredo|a trama)\b", f, re.I):
            uteis = [g for g in todas[i:i + 3] if not re.search(
                r"dirigid|produzid|estrelad|lançad|elenco|bilheteria|Oscar|prêmio|crítica|estre(ou|ia)|milhões|filmagens", g, re.I)]
            return " ".join(uteis)
    return ""


def trecho(texto, alvo=300, maximo=420):
    """Primeiras frases inteiras, sem os nomes dos atores entre parênteses."""
    texto = re.sub(r"\s*\([^()]*\)", "", texto)
    texto = re.sub(r"\s*\[[^\[\]]*\]\??", "", texto)  # marcas como [carece de fontes]?
    saida = ""
    for frase in frases(texto):
        if saida and len(saida) + len(frase) > maximo:
            break
        saida = (saida + " " + frase).strip()
        if len(saida) >= alvo:
            break
    return saida if len(saida) <= maximo else saida[:maximo].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def titulo_unico(t, outros=()):
    """Quando há dois títulos ("X Y ou Z"), fica com o primeiro, a não ser que o filme se chame assim mesmo."""
    t = " ".join(html.unescape(t).split("|")[0].split())  # depois de "|" vem outro campo da ficha
    t = re.sub(r"\s*\((BR|filme|)\)$", "", t.rstrip(" <"))
    t = re.split(r",? \(?ou apenas |, ou | \(ou ", t)[0]
    if " ou " in t and simples(t) in {simples(re.sub(r"\s*\([^()]*\)$", "", o)) for o in outros if o}:
        return t.strip(' "“”,;')
    t = re.sub(r"\s+ou(\s*\(.*)?$", "", t)
    t = re.sub(r"^(\S+ .+?)\s+ou\s+[\"“]?[A-Z0-9À-Ý].*$", r"\1", t.split(" / ")[0])
    return t.strip(' "“”,;')


def titulo_brasileiro(x, art):
    m = re.search(r"\|\s*t[íi]tulo[-_ ]?(?:bra|br|pb)\s*=[ \t]*([^\n]*)", art["ficha"], re.I)
    if m:
        t = re.sub(r"<ref[^>]*/>|<ref.*?(</ref>|$)|<!--.*?-->|\{\{.*?\}\}", "", m[1])
        t = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", t)
        t = re.split(r"<br|\n", t)[0]
        t = re.sub(r"<[^>]+>|'{2,}", "", t).strip(" |;{}")
        if re.search(r"\w", t.split("|")[0]) and not re.match(r"[\w-]+\s*=", t):
            return t
    m = re.search(r"\((?:[^()]*;\s*)?(?:bra|pt-br|bra/prt|prt/bra)\s*:\s*([^;()]+)", art["texto"][:400], re.I)
    if m:
        return m[1].strip()
    return x.get("tbr") or re.sub(r"\s*\([^()]*\)$", "", art["artigo"]) or x.get("tpt")


# ---------- 3. Montagem ----------
def simples(s):
    s = unicodedata.normalize("NFD", s.lower())
    return re.sub(r"[^a-z0-9]+", " ", "".join(c for c in s if not unicodedata.combining(c))).strip()


def montar(filmes, artigos):
    arquivo = PASTA / "climas.json"
    climas = json.loads(arquivo.read_text(encoding="utf8")) if arquivo.exists() else {}
    prontos, fracos, fora = [], set(), 0
    for q, x in filmes:
        art, brutos = artigos[q], x.get("gen", "")
        intro, enredo = separar(art["texto"])
        base = enredo if len(enredo) >= 120 else historia(intro)
        nosso = climas.get(x.get("imdb"), {})
        sem_historia = len(base) < 100 and "sinopse" not in nosso
        if barrado(x, art):
            fora += 1
            continue
        generos = [nome for nome, padrao in GENEROS if re.search(padrao, brutos, re.I)][:4]
        paises = sorted(x["pais"].split("|") if x.get("pais") else [], key=lambda p: p != "Brasil")[:3]
        f = {"titulo": TITULOS.get(x.get("imdb")) or titulo_unico(titulo_brasileiro(x, art), (x.get("tbr"), x.get("tpt"), art["artigo"])), "ano": int(x["ano"]), "direcao": ", ".join(x["dir"].split("|")[:3]),
             "generos": generos, "pais": ", ".join(paises), "sinopse": trecho(base), "wiki": art["artigo"]}
        if re.fullmatch(r"tt\d+", x.get("imdb", "")):
            f["imdb"] = x["imdb"]
        if nosso:
            f["clima"] = nosso["clima"]
            if "sinopse" in nosso:
                f.update(sinopse=nosso["sinopse"], propria=True)
        nomes = {simples(t) for t in (f["titulo"], x.get("tbr", ""), x.get("tpt", ""), art["artigo"]) if t}
        if sem_historia:
            fracos.add(len(prontos))  # só fica se houver uma sinopse sua
        prontos.append((f, nomes))
    # As sinopses escritas à mão têm prioridade sobre as da Wikipédia
    proprios, usados, soltos = PASTA / "meus_filmes.json", set(), []
    for meu in json.loads(proprios.read_text(encoding="utf8")) if proprios.exists() else []:
        perto = [i for i, (f, _) in enumerate(prontos) if i not in usados and abs(f["ano"] - meu["ano"]) <= 1]
        curto = simples(meu["titulo"].split(":")[0])
        iguais = [i for i in perto if simples(meu["titulo"]) in prontos[i][1] or curto in prontos[i][1]]
        if not iguais:  # título diferente: aceita se direção e ano apontarem para um filme só
            sobrenomes = {simples(n).split()[-1] for n in re.split(r", | e ", meu["direcao"]) if simples(n)}
            iguais = [i for i in perto if sobrenomes & set(simples(prontos[i][0]["direcao"]).split())]
        if len(iguais) == 1:
            i = iguais[0]
            usados.add(i)
            f = prontos[i][0]
            f.update({k: v for k, v in meu.items() if k != "wiki"})
            f["propria"] = True
            f.pop("clima", None)  # a sua sinopse já fala do clima
        else:
            soltos.append(meu["titulo"])
            prontos.append(({**meu, "propria": True}, set()))
            usados.add(len(prontos) - 1)
    if soltos and filmes:
        nomes = ", ".join(soltos[:20]) + (" e outros" if len(soltos) > 20 else "")
        print(f"  {len(soltos)} dos seus filmes entraram sem links (confira se algum repetiu): {nomes}")
    lista = [f for i, (f, _) in enumerate(prontos) if i not in fracos or i in usados]
    print(f"  {fora + len(prontos) - len(lista)} filmes ficaram de fora por falta de ano, direção ou enredo, ou por ainda não terem estreado")
    # O título fica fora do texto: com ele, "poderosos" puxava O Poderoso Chefão
    return lista, [texto_do_modelo(f) for f in lista]


def texto_do_modelo(f):
    # com a frase de clima, uma sinopse curta: senão a história abafa o clima
    historia = f"{f['clima']} {trecho(f['sinopse'], 80, 200)}" if f.get("clima") else f["sinopse"]
    return f"title: none | text: {', '.join(f['generos'])}. {historia}"


def atualizar_descricoes():
    """Aplica climas.json e meus_filmes.json ao catálogo pronto e recalcula só os filmes que mudaram."""
    ler = lambda nome, a, z: (lambda t: json.loads(t[t.index(a):t.rindex(z) + 1]))((PASTA / nome).read_text(encoding="utf8"))
    filmes, v = ler("filmes.js", "[", "]"), ler("vetores.js", "{", "}")
    if v["id"] != assinatura(filmes):
        sys.exit("vetores.js não corresponde a filmes.js. Gere o catálogo inteiro.")
    vetores = np.frombuffer(base64.b64decode(v["dados"]), np.int8).reshape(-1, v["dim"]).astype(np.float32) * v["escala"]
    climas = json.loads((PASTA / "climas.json").read_text(encoding="utf8"))
    meus = {(simples(m["titulo"]), m["ano"]): m for m in json.loads((PASTA / "meus_filmes.json").read_text(encoding="utf8"))}
    mudou = []
    for i, f in enumerate(filmes):
        antes = texto_do_modelo(f)
        if f.get("propria") and "clima" not in f:
            f["sinopse"] = meus.get((simples(f["titulo"]), f["ano"]), f)["sinopse"]
        elif f.get("imdb") in climas:
            nosso = climas[f["imdb"]]
            f["clima"] = nosso["clima"]
            if "sinopse" in nosso:
                f.update(sinopse=nosso["sinopse"], propria=True)
        if texto_do_modelo(f) != antes:
            mudou.append(i)
    if mudou:
        vetores[mudou] = vetorizar([texto_do_modelo(filmes[i]) for i in mudou])
        gravar(filmes, vetores)
    print(f"{len(mudou)} filmes atualizados")


# ---------- 4. Vetores ----------
def vetorizar(textos):
    """Mesmo modelo compactado que o navegador usa, para os números combinarem."""
    import onnxruntime as ort
    from huggingface_hub import hf_hub_download
    from tokenizers import Tokenizer
    tok = Tokenizer.from_file(hf_hub_download(MODELO, "tokenizer.json"))
    tok.enable_truncation(256)
    hf_hub_download(MODELO, "onnx/model_quantized.onnx_data")  # os pesos ficam ao lado do modelo
    rede = ort.InferenceSession(hf_hub_download(MODELO, "onnx/model_quantized.onnx"), providers=["CPUExecutionProvider"])
    saida = []
    for n, texto in enumerate(textos, 1):
        cod = tok.encode(texto)
        usar = [i for i, m in enumerate(cod.attention_mask) if m]
        ids = np.array([[cod.ids[i] for i in usar]], dtype=np.int64)
        v = rede.run(["sentence_embedding"], {"input_ids": ids, "attention_mask": np.ones_like(ids)})[0][0]
        saida.append(v / np.linalg.norm(v))
        if n % 20 == 0 or n == len(textos):
            print(f"\r  vetores: {n} de {len(textos)}", end="", flush=True)
    print()
    return np.array(saida, dtype=np.float32)


def assinatura(filmes):  # igual à função de mesmo nome no index.html
    h = 5381
    for c in MODELO + "\n" + "\n".join(f["titulo"] + "|" + f.get("clima", "") + "|" + f["sinopse"] for f in filmes):
        h = ((h * 33) ^ ord(c)) & 0xFFFFFFFF
    return str(h)


def gravar(filmes, vetores):
    linhas = ",\n".join("  " + json.dumps(f, ensure_ascii=False) for f in filmes)
    (PASTA / "filmes.js").write_text(
        "// Gerado por gerar_catalogo.py. Dados: Wikidata (CC0) e Wikipédia em português (CC BY-SA 4.0).\n"
        f"window.FILMES = [\n{linhas}\n];\n", encoding="utf8")
    escala = float(np.abs(vetores).max() / 127)
    dados = base64.b64encode(np.round(vetores / escala).astype(np.int8).tobytes()).decode()
    (PASTA / "vetores.js").write_text("window.VETORES = " + json.dumps(
        {"id": assinatura(filmes), "dim": int(vetores.shape[1]), "escala": escala, "dados": dados}) + ";\n", encoding="utf8")
    # Muda o endereço dos arquivos a cada geração, para ninguém ver a lista antiga guardada no navegador
    pagina = PASTA / "index.html"
    if pagina.exists():
        texto = re.sub(r'((?:filmes|vetores)\.js\?v=)\d+', rf'\g<1>{assinatura(filmes)}', pagina.read_text(encoding="utf8"))
        pagina.write_text(texto, encoding="utf8")


# ---------- 5. Notas da crítica ----------
CRITICA = {"Q105584": (0, r"(\d+(?:[.,]\d+)?)\s*/\s*10", 1), "Q150248": (1, r"(\d+)(?:\s*/\s*100)?", 10)}  # Rotten Tomatoes, Metacritic


def ler_notas(linhas):
    """Fica com a nota mais recente de cada site, de 0 a 10. O percentual do tomatômetro não entra: mede aprovação, não nota."""
    achadas = {}
    for x in sorted(linhas, key=lambda x: x.get("d", "")):
        lugar, padrao, divisor = CRITICA[x["r"].rsplit("/", 1)[1]]
        m = re.fullmatch(padrao, x["s"].strip())
        valor = float(m[1].replace(",", ".")) / divisor if m else -1
        if 0 <= valor <= 10:
            achadas.setdefault(x["i"], [None, None])[lugar] = round(valor, 1)
    return dict(sorted(achadas.items()))


def gravar_notas(filmes):
    ids, linhas = sorted({f["imdb"] for f in filmes if f.get("imdb")}), []
    for i in range(0, len(ids), 200):
        valores = " ".join(f'"{c}"' for c in ids[i:i + 200])
        linhas += sparql(f"""SELECT DISTINCT ?i ?r ?s ?d WHERE {{
            VALUES ?i {{ {valores} }} VALUES ?r {{ wd:Q105584 wd:Q150248 }}
            ?f wdt:P345 ?i; p:P444 ?n. ?n ps:P444 ?s; pq:P447 ?r; wikibase:rank ?k.
            FILTER(?k != wikibase:DeprecatedRank) OPTIONAL {{ ?n pq:P585 ?d }} }}""")
        time.sleep(1)
    notas = ler_notas(linhas)
    dados = json.dumps(notas, separators=(",", ":"))
    (PASTA / "notas.js").write_text("// Gerado por gerar_catalogo.py. Código do IMDb: [Rotten Tomatoes, Metacritic], de 0 a 10. Dados: Wikidata (CC0).\n"
                                    f"window.NOTAS = {dados};\n", encoding="utf8")
    pagina = PASTA / "index.html"
    if pagina.exists():
        versao = zlib.crc32(dados.encode())
        pagina.write_text(re.sub(r'(src="notas\.js)[^"]*"', rf'\1?v={versao}"', pagina.read_text(encoding="utf8")), encoding="utf8")
    print(f"Notas da crítica: {len(notas)} de {len(filmes)} filmes")


def main():
    p = argparse.ArgumentParser(description="Gera filmes.js e vetores.js")
    p.add_argument("--total", type=int, default=3000, help="quantos filmes o catálogo deve ter (padrão: 3000)")
    p.add_argument("--brasileiros", type=int, help="máximo de brasileiros garantidos (padrão: um oitavo do total)")
    p.add_argument("--so-meus", action="store_true", help="usa só os filmes de meus_filmes.json, sem consultar a Wikipédia")
    p.add_argument("--so-notas", action="store_true", help="só atualiza as notas da crítica dos filmes que já estão em filmes.js")
    p.add_argument("--so-descricoes", action="store_true", help="só aplica as mudanças de climas.json e meus_filmes.json")
    a = p.parse_args()
    if a.so_descricoes:
        return atualizar_descricoes()
    if a.so_notas:
        js = (PASTA / "filmes.js").read_text(encoding="utf8")
        gravar_notas(json.loads(js[js.index("["):js.rindex("]") + 1]))
        return
    filmes, artigos = [], {}
    if not a.so_meus:
        print("1/4 Escolhendo os filmes no Wikidata")
        filmes = detalhar(listar(a.total, a.total // 8 if a.brasileiros is None else a.brasileiros))
        print("2/4 Lendo os enredos na Wikipédia")
        filmes, artigos = ler_artigos(filmes, a.total)
    print("3/4 Montando o catálogo")
    catalogo, textos = montar(filmes, artigos)
    print("4/4 Calculando os vetores (na primeira vez, baixa 310 MB)")
    gravar(catalogo, vetorizar(textos))
    if not a.so_meus:
        gravar_notas(catalogo)
    print(f"Pronto: {len(catalogo)} filmes, {sum('Brasil' in f['pais'] for f in catalogo)} brasileiros. Abra o index.html.")


if __name__ == "__main__":
    main()
