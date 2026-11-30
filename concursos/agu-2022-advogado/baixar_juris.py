"""Baixa das fontes oficiais do STF o texto da jurisprudência citada no plano e grava juris/juris.json.

- Acórdãos (ADI, RE, MS...): ementa pela API do portal de jurisprudência do STF.
- Súmulas e súmulas vinculantes: enunciado pela mesma API.
- Temas de repercussão geral: título e tese pelo portal do STF.

Incremental: só busca chaves que ainda não estão no arquivo. Use --tudo para rebaixar tudo.
"""
import codecs
import html
import json
import re
import sys
import time
import urllib.request
from datetime import date
from pathlib import Path

import juris_popup

AQUI = Path(__file__).parent
API = "https://jurisprudencia.stf.jus.br/api/search/search"
DOC = "https://jurisprudencia.stf.jus.br/pages/search/{}/false"
PORTAL = "https://portal.stf.jus.br/jurisprudenciaRepercussao/"
UA = {"User-Agent": "Mozilla/5.0 (estudo pessoal; leitura de jurisprudência)"}

codecs.register_error("latin1", lambda e: (e.object[e.start:e.end].decode("latin-1"), e.end))


def api(q: str, size: int = 20) -> list[dict]:
    corpo = {"query": {"bool": {"filter": [{"query_string": {"default_operator": "AND", "fields": ["titulo"], "query": q}}]}},
             "size": size}
    req = urllib.request.Request(API, data=json.dumps(corpo).encode(), headers={**UA, "Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=60))
    return [h["_source"] for h in r["result"]["hits"]["hits"]]


def pagina(url: str) -> str:
    b = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
    t = b.decode("utf-8", errors="latin1")
    t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", t, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t))).strip()


def limpa(t: str) -> str:
    return re.sub(r"\s+", " ", (t or "").replace("\r", " ")).strip()


def paragrafos(t: str) -> list[str]:
    """Separa a ementa em parágrafos nos itens numerados ("1.", "2.", "I –")."""
    t = limpa(t)
    partes = re.split(r"(?<=[.;:])\s+(?=(?:\d{1,2}\.|[IVX]{1,5}\s*[–-]|[a-z]\))\s)", t)
    return [p for p in partes if p]


def dmy(s: str) -> str:
    try:
        return date.fromisoformat(s[:10]).strftime("%d/%m/%Y")
    except (TypeError, ValueError):
        return ""


def fmt_num(n: str) -> str:
    return f"{int(n):,}".replace(",", ".")


def acordao(classe: str, num: str) -> dict | None:
    alvo = f"{classe} {num}"
    hits = api(f'"{alvo}"')
    exatos = [s for s in hits if s.get("base") == "acordaos" and s.get("titulo", "").strip() == alvo]
    variantes = [s for s in hits if s.get("base") == "acordaos" and s.get("titulo", "").startswith(alvo + " ")]
    escolhido = sorted(exatos or variantes, key=lambda s: s.get("julgamento_data", ""), reverse=True)
    if escolhido:
        s = escolhido[0]
        rel = (s.get("relator_processo_nome") or "").title().replace(" De ", " de ").replace(" Da ", " da ")
        uf = s.get("procedencia_geografica_uf_sigla") or ""
        tit = f"{s['titulo'].replace(num, fmt_num(num), 1)}{'/' + uf if uf else ''}"
        sub = ", ".join(x for x in (f"Rel. Min. {rel}" if rel else "", s.get("orgao_julgador", ""),
                                    f"j. {dmy(s.get('julgamento_data', ''))}" if s.get("julgamento_data") else "") if x)
        return {"t": tit, "s": sub, "x": paragrafos(s.get("ementa_texto", "")), "r": "Ementa oficial (STF, portal de jurisprudência).",
                "u": DOC.format(s["id"])}
    info = [s for s in hits if s.get("base") == "novo_informativo" and s.get("titulo", "").strip() == alvo]
    if info:
        s = sorted(info, key=lambda s: s.get("julgamento_data", ""), reverse=True)[0]
        return {"t": f"{classe} {fmt_num(num)}", "s": f"Informativo STF {s.get('volume_informativo', '')}, j. {dmy(s.get('julgamento_data', ''))}",
                "x": [limpa(s.get("titulo_noticia", ""))] + paragrafos(s.get("conteudo_noticia", "")),
                "r": "Resumo do Informativo do STF (acórdão sem ementa indexada).",
                "u": s.get("informativo_url") or s.get("acompanhamento_processual_url", "")}
    dec = [s for s in hits if s.get("base") == "decisoes" and s.get("titulo", "").startswith(alvo)]
    if dec:
        s = sorted(dec, key=lambda s: s.get("julgamento_data", ""))[0]
        texto = limpa(s.get("decisao_texto", ""))
        corte = texto[:3000].rsplit(". ", 1)[0] + ". […]" if len(texto) > 3000 else texto
        return {"t": f"{s['titulo'].replace(num, fmt_num(num), 1)}", "s": f"Decisão monocrática, j. {dmy(s.get('julgamento_data', ''))}",
                "x": paragrafos(corte), "r": "Decisão oficial (STF, portal de jurisprudência), trecho inicial.",
                "u": DOC.format(s["id"])}
    return {"t": f"{classe} {fmt_num(num)}", "s": "Sem acórdão ou decisão indexados no portal de jurisprudência",
            "x": ["Ação ainda sem julgamento publicado na base de jurisprudência do STF. Consulte o andamento processual."],
            "r": "Portal do STF, acompanhamento processual.",
            "u": f"https://portal.stf.jus.br/processos/listarProcessos.asp?classe={classe}&numeroProcesso={num}"}


def sumula(num: str, vinculante: bool) -> dict | None:
    alvo = f"Súmula vinculante {num}" if vinculante else f"Súmula {num}"
    for s in api(f'"{alvo}"'):
        if s.get("base") == "sumulas" and s.get("titulo", "").strip().lower() == alvo.lower():
            sit = s.get("situacao_sumula", "")
            sub = ", ".join(x for x in (f"aprovada em {dmy(s.get('julgamento_data', ''))}" if s.get("julgamento_data") else "",
                                        sit if sit and sit != "Aprovada" else "") if x)
            return {"t": ("Súmula Vinculante " if vinculante else "Súmula ") + num + " do STF", "s": sub,
                    "x": [limpa(s.get("sumula_texto", ""))], "r": "Enunciado oficial (STF, portal de jurisprudência).",
                    "u": DOC.format(s["id"])}
    return None


def tema(num: str) -> dict | None:
    url = f"{PORTAL}tema.asp?num={num}"
    b = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read().decode("utf-8", errors="latin1")
    t = pagina(url)
    tit = re.search(r"Título:\s*(.*?)\s*Descrição:", t)
    if not tit:
        return None
    desc = re.search(r"Descrição:\s*(.*?)\s*(?:Ver assuntos|Informações gerais)", t)
    lc = re.search(r"Leading Case:\s*([A-Z]+ \d+)", t)
    x = []
    m = re.search(r'href="(verAndamentoProcesso\.asp\?[^"]+)"', b)
    if m:
        t2 = pagina(PORTAL + html.unescape(m.group(1)))
        tese = re.search(r"Tese:\s*(.*?)\s*Andamentos\b", t2)
        if tese and tese.group(1).strip():
            x.append("Tese: " + tese.group(1).strip())
    if not x and desc:
        x.append("Sem tese fixada até o download. Descrição: " + desc.group(1))
    sub = f"Leading case: {lc.group(1)}" if lc else ""
    return {"t": f"Tema {fmt_num(num)} da repercussão geral", "s": sub, "x": [tit.group(1)] + x,
            "r": "Portal do STF, repercussão geral.", "u": url}


def buscar(k: str) -> dict | None:
    classe, num = k.split(" ")
    if classe == "Tema":
        return tema(num)
    if classe == "SV":
        return sumula(num, True)
    if classe == "Súm":
        return sumula(num, False)
    return acordao(classe, num)


def main() -> None:
    fontes = sorted(AQUI.glob("*.md")) + sorted((AQUI / "plano").glob("*.md"))
    chaves = set()
    for f in fontes:
        chaves |= juris_popup.chaves_em(f.read_text(encoding="utf-8"))
    arq = juris_popup.ARQ
    arq.parent.mkdir(exist_ok=True)
    dados = {} if "--tudo" in sys.argv or not arq.exists() else json.loads(arq.read_text(encoding="utf-8"))
    novas = sorted(chaves - set(dados))
    print(len(chaves), "referências;", len(novas), "a baixar")
    falhas = []
    for i, k in enumerate(novas, 1):
        try:
            d = buscar(k)
        except Exception as e:  # noqa: BLE001
            print(f"  [{i}/{len(novas)}] {k}: erro {e}")
            falhas.append(k)
            continue
        if d:
            dados[k] = d
            print(f"  [{i}/{len(novas)}] {k}: {d['t']} {d['s']}")
        else:
            falhas.append(k)
            print(f"  [{i}/{len(novas)}] {k}: não localizado")
        if i % 10 == 0:
            arq.write_text(json.dumps(dados, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
        time.sleep(1.2)
    arq.write_text(json.dumps(dados, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print("gravado:", arq, len(dados), "itens; sem texto:", falhas)


if __name__ == "__main__":
    main()
