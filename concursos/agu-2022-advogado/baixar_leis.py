"""Baixa do Planalto o texto das leis citadas no plano e extrai cada artigo.

Saída: legislacao/<chave>.json = {"nome": ..., "url": ..., "arts": {"5": [linhas], "107-A": [...]}}
O HTML bruto fica em legislacao/_html/ (fora do git). O texto revogado (<strike>) é descartado.
Uso: python baixar_leis.py [chave ...]
"""
import html
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

AQUI = Path(__file__).parent
DEST = AQUI / "legislacao"
P = "https://www.planalto.gov.br/ccivil_03/"

# chave -> (nome curto, URL)
LEIS = {
    "cf": ("Constituição Federal de 1988", P + "constituicao/constituicao.htm"),
    "cpc": ("CPC (Lei 13.105/2015)", P + "_ato2015-2018/2015/lei/l13105.htm"),
    "lindb": ("LINDB (Decreto-Lei 4.657/1942)", P + "decreto-lei/del4657compilado.htm"),
    "l9868": ("Lei 9.868/1999 (ADI e ADC)", P + "leis/l9868.htm"),
    "l9882": ("Lei 9.882/1999 (ADPF)", P + "leis/l9882.htm"),
    "l13300": ("Lei 13.300/2016 (mandado de injunção)", P + "_ato2015-2018/2016/lei/l13300.htm"),
    "l12016": ("Lei 12.016/2009 (mandado de segurança)", P + "_ato2007-2010/2009/lei/l12016.htm"),
    "l4717": ("Lei 4.717/1965 (ação popular)", P + "leis/l4717.htm"),
    "l7347": ("Lei 7.347/1985 (ação civil pública)", P + "leis/l7347orig.htm"),
    "l9507": ("Lei 9.507/1997 (habeas data)", P + "leis/l9507.htm"),
    "l9504": ("Lei 9.504/1997 (eleições)", P + "leis/l9504.htm"),
    "l9096": ("Lei 9.096/1995 (partidos)", P + "leis/l9096.htm"),
    "l9709": ("Lei 9.709/1998 (plebiscito e referendo)", P + "leis/l9709.htm"),
    "l8080": ("Lei 8.080/1990 (SUS)", P + "leis/l8080.htm"),
    "l1079": ("Lei 1.079/1950 (crimes de responsabilidade)", P + "leis/l1079.htm"),
    "l4320": ("Lei 4.320/1964", P + "leis/l4320.htm"),
    "lc73": ("LC 73/1993 (Lei Orgânica da AGU)", P + "leis/lcp/lcp73.htm"),
    "lc64": ("LC 64/1990 (inelegibilidades)", P + "leis/lcp/lcp64.htm"),
    # Tratados (texto anexo ao decreto de promulgação; dispositivos citados como "artigo N")
    "viena": ("Convenção de Viena sobre o Direito dos Tratados (Decreto 7.030/2009)",
              P + "_ato2007-2010/2009/decreto/d7030.htm"),
    "cadh": ("Convenção Americana sobre Direitos Humanos (Decreto 678/1992)", P + "decreto/d0678.htm"),
}
TRATADOS = {"viena", "cadh"}

NOTA = re.compile(r"\((?:\s*(?:Reda[çc][ãa]o dada|Inclu[íi]d[oa]|Vide|Renumerad[oa]|Regulamento|Promulga[çc][ãa]o"
                  r"|Produ[çc][ãa]o de efeitos|Vig[êe]ncia|Acrescid[oa]|Expressão|Revogad[oa]|Vetado|VETADO)"
                  r"[^()]*(?:\([^()]*\)[^()]*)*)\)", re.I)
ART = re.compile(r"^Art\.\s*(\d+(?:\.\d+)?)\s*(?:º|°|o)?\s*(-\s*[A-Z])?\s*[.º°-]?\s")
ARTIGO = re.compile(r"^(?:Artigo|ARTIGO)\s+(\d+)()\s*$")  # tratados: "Artigo 27" sozinho, título na linha seguinte


def baixar(chave: str, url: str) -> str:
    bruto = DEST / "_html" / f"{chave}.htm"
    if not bruto.exists():
        bruto.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130 Safari/537.36",
            "Accept": "text/html", "Accept-Language": "pt-BR"})
        bruto.write_bytes(urllib.request.urlopen(req, timeout=90).read())
        time.sleep(1)
    b = bruto.read_bytes()
    try:
        return b.decode("utf-8")
    except UnicodeDecodeError:
        return b.decode("cp1252")


def paragrafos(t: str) -> list[str]:
    t = re.sub(r"<(strike|s|del)\b[^>]*>.*?</\1>", "", t, flags=re.S | re.I)
    saida = []
    for p in re.findall(r"<p\b[^>]*>(.*?)</p>", t, flags=re.S | re.I):
        s = html.unescape(re.sub(r"<[^>]+>", " ", p))
        s = re.sub(r"\s+", " ", s).strip()
        s = NOTA.sub("", s)
        s = re.sub(r"((?:Art\.|§)\s*\d+(?:\.\d+)?)\s+o\b", r"\1º", s)  # "Art. 7 o" (º em <sup>)
        s = re.sub(r"\s+([,;.:])", r"\1", re.sub(r"\s{2,}", " ", s)).strip()
        s = re.sub(r"([.;:])\.+$", r"", s)  # sobra do ponto após nota removida ("texto..")
        if len(re.sub(r"[\W\d_]", "", s)) < 3:  # sobras de texto revogado ("c) ;")
            continue
        saida.append(s)
    return saida


def artigos(chave: str, ps: list[str]) -> dict[str, dict[str, list[str]]]:
    """Agrupa os parágrafos por artigo. Na CF, o ADCT vira uma lei à parte ("adct").
    Nos tratados, só contam os "Artigo N" do texto anexo (os "Art." do decreto de promulgação ficam de fora)."""
    padrao = ARTIGO if chave in TRATADOS else ART
    grupos: dict[str, dict[str, list[str]]] = {chave: {}}
    atual = None
    lei = chave
    for s in ps:
        if chave == "cf" and s.startswith("ATO DAS DISPOSI") and "250" in grupos["cf"]:
            lei, atual = "adct", None
            grupos["adct"] = {}
            continue
        m = padrao.match(s + ("" if chave in TRATADOS else " "))
        if m:
            num = m.group(1).replace(".", "") + (m.group(2) or "").replace(" ", "")
            if num in grupos[lei]:  # numeração repetida (texto original revogado etc.): mantém a primeira
                atual = None
                continue
            atual = grupos[lei].setdefault(num, [])
        if atual is not None:
            if re.match(r"^(TÍTULO|CAPÍTULO|Seção|SEÇÃO|Subseção|LIVRO|PARTE)\b", s):
                atual = None
                continue
            atual.append(s)
    return grupos


def main() -> None:
    escolhidas = sys.argv[1:] or list(LEIS)
    DEST.mkdir(exist_ok=True)
    for chave in escolhidas:
        nome, url = LEIS[chave]
        try:
            ps = paragrafos(baixar(chave, url))
        except Exception as e:  # noqa: BLE001
            print(f"{chave}: ERRO {e}")
            continue
        for lei, arts in artigos(chave, ps).items():
            n, u = (("ADCT (CF/1988)", url) if lei == "adct" else (nome, url))
            (DEST / f"{lei}.json").write_text(json.dumps({"nome": n, "url": u, "arts": arts}, ensure_ascii=False,
                                                         indent=0), encoding="utf-8")
            print(f"{lei}: {len(arts)} artigos")


if __name__ == "__main__":
    main()
