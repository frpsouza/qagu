"""Links com popup para a jurisprudência citada no plano (ADI, RE, MS..., temas de repercussão geral, súmulas).

Os textos vêm de fontes oficiais do STF e ficam em juris/juris.json (baixados por baixar_juris.py):
- acórdãos e súmulas: API do portal de jurisprudência (jurisprudencia.stf.jus.br);
- temas de repercussão geral: portal do STF (tema.asp e verAndamentoProcesso.asp), com a tese fixada.

Chaves: "ADI 3916", "RE 197917", "Tema 733", "SV 25", "Súm 347".
"""
import json
import re
from pathlib import Path

AQUI = Path(__file__).parent
ARQ = AQUI / "juris" / "juris.json"
# resumos em linguagem simples (o que se discutia, o que se decidiu, fundamentos), escritos à mão;
# ficam fora de juris.json para não se perderem quando baixar_juris.py regrava o arquivo
RESUMOS = AQUI / "juris" / "resumos.json"
# fontes que não são do STF (súmulas do STJ, pareceres da AGU), transcritas à mão de fontes oficiais
OUTROS = AQUI / "juris" / "outros.json"

CLASSES = "ADPF|ADI|ADC|ADO|ARE|RE|RMS|MS|MI|HC|HD|Rcl|ACO|AI|Pet|AP|Inq|SS|SL|STA|IF"
NUMERO = r"\d{1,3}(?:\.\d{3})*(?![\d/º°]|\.\d)"
CADEIA = r"((?:\s*(?:,|e)\s*" + NUMERO + r")*)"
PROC = re.compile(r"(?<![\w-])(" + CLASSES + r")\s+(" + NUMERO + r")" + CADEIA)
TEMA = re.compile(r"(?<![\w-])(Temas?)\s+(" + NUMERO + r")" + CADEIA)
SV = re.compile(r"(?<![\w-])(SV|[Ss]úmula [Vv]inculante)\s+(\d{1,3})(?!\d)")
SUM = re.compile(r"(?<![\w-])(Súm\.|Súmulas?)\s+(\d{1,3})(?!\d)((?:\s*(?:,|e)\s*\d{1,3}(?!\d))*+)")
# súmulas do STJ ("Súm. 525 do STJ") têm chave própria ("Súm STJ 525"); as demais de outros tribunais
# ("Súmulas 1 e 2 do TST") ficam sem link
SUM_STJ = re.compile(r"(?<![\w-])(?:Súm\.|Súmula)\s+(\d{1,3})(?!\d)\s+do\s+STJ\b")
# pareceres vinculantes da AGU ("Parecer AGU AC-051/2006")
PARECER = re.compile(r"(?<![\w-])Parecer\s+AGU\s+((?:AC|GQ|GM|JT)-\d{2,3})(?:/(\d{4}))?")
OUTRO_TRIBUNAL = re.compile(r"\s+(?:do|da)\s+(?:STJ|TST|TSE|TCU)\b")
# trechos onde não se põe link: tags HTML e links markdown já existentes
PROTEGE = re.compile(r"<a\b.*?</a>|<[^>]+>|\[[^\]]*\]\([^)]*\)", re.S)


def chave(classe: str, num: str) -> str:
    n = num.replace(".", "")
    if classe.startswith("Tema"):
        return f"Tema {n}"
    if classe in ("SV",) or classe.lower().startswith("súmula vinculante"):
        return f"SV {n}"
    if classe.startswith("Súm"):
        return f"Súm {n}"
    return f"{classe} {n}"


def referencias(texto: str):
    """Gera (ini, fim, chave) para cada número citado, inclusive em cadeias ("ADI 3.406 e 3.470", "Temas 881 e 885")."""
    for rx in (PROC, TEMA):
        for m in rx.finditer(texto):
            classe = m.group(1)
            yield m.start(), m.end(2), chave(classe, m.group(2))
            if m.group(3):
                for n in re.finditer(NUMERO, m.group(3)):
                    a = m.start(3) + n.start()
                    yield a, a + len(n.group(0)), chave(classe, n.group(0))
    for m in SV.finditer(texto):
        yield m.start(), m.end(), chave(m.group(1), m.group(2))
    for m in SUM_STJ.finditer(texto):
        yield m.start(), m.end(), f"Súm STJ {m.group(1)}"
    for m in PARECER.finditer(texto):
        yield m.start(), m.end(), f"Parecer {m.group(1)}"
    for m in SUM.finditer(texto):
        if OUTRO_TRIBUNAL.match(texto, m.end()):
            continue
        yield m.start(), m.end(2), chave(m.group(1), m.group(2))
        # cadeia: "Súm. 346 e 473" -> link também no 473
        for n in re.finditer(r"\d{1,3}", m.group(3)):
            a = m.start(3) + n.start()
            yield a, a + len(n.group(0)), chave("Súm", n.group(0))


def chaves_em(texto: str) -> set[str]:
    return {k for _, _, k in referencias(texto)}


class Linkador:
    def __init__(self) -> None:
        self.dados = json.loads(ARQ.read_text(encoding="utf-8")) if ARQ.exists() else {}
        if OUTROS.exists():
            self.dados.update(json.loads(OUTROS.read_text(encoding="utf-8")))
        resumos = json.loads(RESUMOS.read_text(encoding="utf-8")) if RESUMOS.exists() else {}
        for k, m in resumos.items():
            if k in self.dados:
                self.dados[k] = {**self.dados[k], "m": m}
        self.usados: dict[str, dict] = {}
        self.faltam: set[str] = set()

    def paragrafo(self, par: str) -> str:
        if par.startswith("#"):
            return par
        protegido = [(m.start(), m.end()) for m in PROTEGE.finditer(par)]
        trocas, ocupado = [], []
        for a, b, k in sorted(referencias(par)):
            if any(x < b and a < y for x, y in protegido + ocupado):
                continue
            d = self.dados.get(k)
            if not d or not d.get("x"):
                self.faltam.add(k)
                continue
            self.usados[k] = d
            trocas.append((a, b, f'<a class="jur" href="{d["u"]}" target="_blank" rel="noopener" data-j="{k}">{par[a:b]}</a>'))
            ocupado.append((a, b))
        for a, b, h in sorted(trocas, reverse=True):
            par = par[:a] + h + par[b:]
        return par

    def texto(self, md: str) -> str:
        return "\n\n".join(self.paragrafo(p) for p in md.split("\n\n"))

    def js_dados(self) -> str:
        return "window.JURIS=" + json.dumps(self.usados, ensure_ascii=False, separators=(",", ":")) + ";"


CSS = """
a.jur{color:inherit;text-decoration:underline dotted var(--ac);text-underline-offset:3px;cursor:help}
#pop-lei .sub{color:var(--mut);font-size:.8rem;margin:-.25rem 0 .45rem}
#pop-lei .resumo{margin-top:.7rem;padding:.55rem .75rem;background:var(--code);border-left:3px solid var(--ac);border-radius:4px}
#pop-lei .resumo .rt{font-weight:600;color:var(--ac);font-size:.8rem;text-transform:uppercase;letter-spacing:.04em;margin-bottom:.3rem}
#pop-lei .resumo p{margin:.3rem 0}
#pop-lei .resumo b{color:var(--fg)}
"""
