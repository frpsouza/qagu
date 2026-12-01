"""Liga cada questão dos cadernos oficiais (questoes/provas/<slug>/prova.md) à questão correspondente no Qconcursos.

Entrada: questoes/provas/<slug>/qc-bruto.json (lista do Qconcursos raspada no navegador, fora do git):
    {"qc": "<slug da prova no Qconcursos>", "q": [{"c": "Q2134167", "u": "822e03fb-e7", "t": "enunciado..."}]}
Saída: questoes/provas/<slug>/qc.txt, uma linha por questão do caderno: "<número> <Q-código> <id da URL>".
O casamento é pelo texto (o Qconcursos às vezes pula itens anulados ou muda a ordem).
Uso: python links_cadernos.py [slug ...]
"""
import json
import re
import sys
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

AQUI = Path(__file__).parent
PROVAS = AQUI / "questoes" / "provas"
QC = "https://www.qconcursos.com/questoes-de-concursos/questoes/"

QUESTAO = re.compile(r"^(?:###\s*)?Questão\s+(\d+)\b")
ITEM = re.compile(r"^(\d{1,3})(?:\s+(.*))?$")


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def localizar(md: str, inicio: int = 1) -> tuple[dict[int, str], dict[int, int]]:
    """Número -> texto da questão e número -> linha onde ela começa.

    Múltipla escolha: "### Questão N" (ou "Questão N"); certo/errado: linha iniciada pelo número do item.
    """
    linhas = md.splitlines()
    mult = any(QUESTAO.match(x) for x in linhas)
    res: dict[int, str] = {}
    pos: dict[int, int] = {}
    atual = None
    esperado = inicio
    for i, ln in enumerate(linhas):
        ln = ln.strip()
        if mult:
            m = QUESTAO.match(ln)
            if m:
                atual = int(m.group(1))
                res[atual], pos[atual] = "", i
                continue
            if ln.startswith(("<!--", "#")):
                continue
            if atual is not None and len(res[atual]) < 400:
                res[atual] += " " + ln
            continue
        m = ITEM.match(ln)
        # item certo/errado: número na sequência (o seguinte ao último, tolera saltos pequenos)
        if m and esperado <= int(m.group(1)) <= esperado + 3:
            atual = int(m.group(1))
            esperado = atual + 1
            res[atual] = m.group(2) or (linhas[i + 1].strip() if i + 1 < len(linhas) else "")
            pos[atual] = i
    return {k: norm(v) for k, v in res.items()}, pos


def itens(md: str) -> dict[int, str]:
    return localizar(md)[0]


def carregar(slug: str) -> dict[int, tuple[str, str]]:
    """Número da questão -> (Q-código, URL), a partir de questoes/provas/<slug>/qc.txt."""
    arq = PROVAS / slug / "qc.txt"
    if not arq.exists():
        return {}
    res = {}
    for ln in arq.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            n, cod, uid = ln.split()
            res[int(n)] = (cod, QC + uid)
    return res


def linkar(md: str, mapa: dict[int, tuple[str, str]]) -> str:
    """Põe no número de cada questão do caderno o link para a questão no Qconcursos."""
    if not mapa:
        return md
    linhas = md.splitlines()
    _, pos = localizar(md)
    for n, i in pos.items():
        if n not in mapa:
            continue
        cod, url = mapa[n]
        a = f'<a class="q" href="{url}" target="_blank" rel="noopener" title="{cod} no Qconcursos">'
        ln = linhas[i]
        m = re.match(r"^(\s*(?:###\s*)?)(Questão\s+\d+)(.*)$", ln) or re.match(r"^(\s*)(\d{1,3})(.*)$", ln)
        linhas[i] = f"{m.group(1)}{a}{m.group(2)}</a>{m.group(3)}"
    return "\n".join(linhas) + ("\n" if md.endswith("\n") else "")


def casar(its: dict[int, str], qs: list[dict]) -> dict[int, dict]:
    textos = [norm(q["t"]) for q in qs]
    usados: set[int] = set()
    res: dict[int, dict] = {}
    j0 = 0
    for n in sorted(its):
        alvo = its[n][:160]
        if len(alvo) < 15:
            continue
        melhor, pont = None, 0.0
        # procura primeiro perto da posição esperada (a ordem quase sempre coincide)
        ordem = sorted(range(len(qs)), key=lambda j: abs(j - j0))
        for j in ordem:
            if j in usados:
                continue
            t = textos[j]
            if alvo[:80] in t:
                melhor, pont = j, 1.0
                break
            sm = SequenceMatcher(None, alvo, t[-len(alvo) - 40:] if len(t) > len(alvo) + 40 else t, autojunk=False)
            r = sm.find_longest_match(0, len(alvo), 0, len(sm.b)).size / len(alvo)
            if r > pont:
                melhor, pont = j, r
        if melhor is not None and pont >= 0.6:
            res[n] = qs[melhor]
            usados.add(melhor)
            j0 = melhor + 1
    return res


def main() -> None:
    slugs = sys.argv[1:] or sorted(p.parent.name for p in PROVAS.glob("*/qc-bruto.json"))
    for slug in slugs:
        bruto = json.loads((PROVAS / slug / "qc-bruto.json").read_text(encoding="utf-8"))
        its = itens((PROVAS / slug / "prova.md").read_text(encoding="utf-8"))
        res = casar(its, bruto["q"])
        (PROVAS / slug / "qc.txt").write_text(
            "".join(f"{n} {q['c']} {q['u']}\n" for n, q in sorted(res.items())), encoding="utf-8")
        faltam = [n for n in sorted(its) if n not in res]
        print(f"{slug}: {len(its)} questões no caderno, {len(bruto['q'])} no Qconcursos, {len(res)} ligadas;"
              f" sem par: {faltam[:30]}{'…' if len(faltam) > 30 else ''}")


if __name__ == "__main__":
    main()
