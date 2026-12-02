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
    # Direito Administrativo
    "l8112": ("Lei 8.112/1990 (servidores federais)", P + "leis/l8112cons.htm"),
    "l9784": ("Lei 9.784/1999 (processo administrativo federal)", P + "leis/l9784.htm"),
    "l14133": ("Lei 14.133/2021 (licitações e contratos)", P + "_ato2019-2022/2021/lei/l14133.htm"),
    "l8429": ("Lei 8.429/1992 (improbidade)", P + "leis/l8429.htm"),
    "l12846": ("Lei 12.846/2013 (anticorrupção)", P + "_ato2011-2014/2013/lei/l12846.htm"),
    "l8987": ("Lei 8.987/1995 (concessões)", P + "leis/l8987cons.htm"),
    "l11079": ("Lei 11.079/2004 (PPP)", P + "_ato2004-2006/2004/lei/l11079.htm"),
    "l11107": ("Lei 11.107/2005 (consórcios públicos)", P + "_ato2004-2006/2005/lei/l11107.htm"),
    "l13303": ("Lei 13.303/2016 (estatais)", P + "_ato2015-2018/2016/lei/l13303.htm"),
    "l13848": ("Lei 13.848/2019 (agências reguladoras)", P + "_ato2019-2022/2019/lei/l13848.htm"),
    "l13019": ("Lei 13.019/2014 (parcerias com OSC)", P + "_ato2011-2014/2014/lei/l13019.htm"),
    "l9790": ("Lei 9.790/1999 (OSCIP)", P + "leis/l9790.htm"),
    "l9637": ("Lei 9.637/1998 (organizações sociais)", P + "leis/l9637.htm"),
    "l9636": ("Lei 9.636/1998 (bens imóveis da União)", P + "leis/l9636.htm"),
    "l9873": ("Lei 9.873/1999 (prescrição da ação punitiva)", P + "leis/l9873.htm"),
    "l12527": ("Lei 12.527/2011 (acesso à informação)", P + "_ato2011-2014/2011/lei/l12527.htm"),
    "l13709": ("Lei 13.709/2018 (LGPD)", P + "_ato2015-2018/2018/lei/l13709.htm"),
    "l8629": ("Lei 8.629/1993 (reforma agrária)", P + "leis/l8629.htm"),
    "l4132": ("Lei 4.132/1962 (desapropriação por interesse social)", P + "leis/l4132.htm"),
    "dl200": ("Decreto-Lei 200/1967 (organização da administração federal)", P + "decreto-lei/del0200.htm"),
    "dl3365": ("Decreto-Lei 3.365/1941 (desapropriação)", P + "decreto-lei/del3365.htm"),
    "dl25": ("Decreto-Lei 25/1937 (tombamento)", P + "decreto-lei/del0025.htm"),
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
