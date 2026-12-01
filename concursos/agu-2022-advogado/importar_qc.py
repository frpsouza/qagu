"""Gera questoes/md/<Q>.md para as questões do Qconcursos (Direito Constitucional, 2024+, cargos jurídicos de nível AGU)
ligadas ao caderno oficial e ao gabarito definitivo do Cebraspe (questoes/provas/<slug>/).

Entrada: questoes/dumps/qc-constitucional-pos2023.json (raspado do Qconcursos no navegador).
Saída: questoes/md/Q*.md, questoes/provas/<slug>/qc-bruto.json e qc.txt, questoes/pos2023.json (resumo).
Uso: python importar_qc.py
"""
import json
import re
from difflib import SequenceMatcher
from pathlib import Path

from links_cadernos import PROVAS, casar, itens, localizar, norm

AQUI = Path(__file__).parent
Q = AQUI / "questoes"
MD = Q / "md"

SLUGS = [("Maceió", "camara-maceio-2024-procurador"), ("DPE-AC", "dpe-ac-2024-defensor"), ("PC-PE", "pc-pe-2024-delegado"),
         ("PGE-PR", "pge-pr-2024"), ("PGE-RN", "pge-rn-2024-procurador"), ("Cachoeiro", "pgm-cachoeiro-2024-procurador"),
         ("Camaçari", "pgm-camacari-2024-procurador"), ("Cuiabá", "pgm-cuiaba-2024"), ("Mossoró", "pgm-mossoro-2024-procurador"),
         ("TC-DF", "tcdf-2024-procurador"), ("PC-CE", "pc-ce-2025-delegado"), ("PGE-ES", "pge-es-2025"),
         ("PGE-PI", "pge-pi-2025-procurador"), ("Polícia Federal", "pf-2025-delegado"), ("Andradina", "pgm-andradina-2025-procurador"),
         ("Aracaju", "pgm-aracaju-2024"), ("Boa Vista", "camara-boa-vista-2025-procurador"), ("PC-DF", "pc-df-2026-delegado"),
         ("PC-MA", "pc-ma-2026-delegado"), ("PGE-AL", "pge-al-2026"), ("Porto Velho", "pgm-porto-velho-2026")]


def slug_de(prova: str) -> str | None:
    for chave, s in SLUGS:
        if chave in prova:
            return s
    return None


def gabarito(slug: str) -> dict[int, str]:
    res = {}
    for ln in (PROVAS / slug / "gabarito.md").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\|\s*([\d.]+)\s*\|\s*(\S+)\s*\|", ln)
        if m and m.group(1).isdigit():
            res[int(m.group(1))] = m.group(2)
    return res


def alternativas_caderno(md: str, pos: dict[int, int], n: int) -> dict[str, str]:
    linhas = md.splitlines()
    ini = pos[n]
    fim = min([p for p in pos.values() if p > ini] or [len(linhas)])
    alts, atual = {}, None
    for ln in linhas[ini:fim]:
        m = re.match(r"^([A-E])\s+(.*)$", ln.strip())
        if m:
            atual = m.group(1)
            alts[atual] = m.group(2)
        elif atual and ln.strip() and not ln.startswith(("<!--", "#")):
            alts[atual] += " " + ln.strip()
    return alts


def letra_caderno(alt_qc: str, alts: dict[str, str]) -> str | None:
    a = norm(alt_qc)
    for l, t in alts.items():
        nt = norm(t)
        if nt and (nt == a or nt[:50] == a[:50]):
            return l
    return None


def limpa_alt(t: str) -> str:
    return re.sub(r"^[A-E]\s+", "", t.strip())


def casar_mc(prova: str, pos: dict[int, int], livres: list[int], qs: list[dict]) -> dict[int, dict]:
    """Múltipla escolha: casa pelo enunciado (texto antes da alternativa A) e pelas alternativas."""
    linhas = prova.splitlines()
    cand = []
    for n in livres:
        ini = pos[n]
        enun = []
        resto = linhas[ini + 1:]
        for k, ln in enumerate(resto):
            prox = next((x.strip() for x in resto[k + 1:] if x.strip()), "")
            if re.match(r"^A\s", ln.strip()) and re.match(r"^B\s", prox):
                break
            enun.append(ln)
        alts = alternativas_caderno(prova, pos, n)
        if alts:
            cand.append((n, norm(" ".join(enun)), {l: norm(t) for l, t in alts.items()}))
    pares = []
    for q in qs:
        ne = norm(q["enunciado"])
        na = [norm(limpa_alt(a)) for a in q["alternativas"]]
        for n, ce_, alts in cand:
            r = SequenceMatcher(None, ne[:300], ce_[:300], autojunk=False).ratio() if ne else 0
            ok = sum(any(a and (a == t or a[:40] == t[:40]) for t in alts.values()) for a in na)
            pares.append((r + ok / max(len(na), 1), r, ok, n, q))
    res, usados = {}, set()
    for tot, r, ok, n, q in sorted(pares, key=lambda x: -x[0]):
        if n in res or q["codigo"] in usados or ok < 3 or r < 0.5:
            continue
        res[n] = {"c": q["codigo"], "u": q["uuid"], "t": q["enunciado"]}
        usados.add(q["codigo"])
    return res


def main() -> None:
    R = json.loads((Q / "dumps" / "qc-constitucional-pos2023.json").read_text(encoding="utf-8"))
    por: dict[str, list[dict]] = {}
    for r in R:
        s = slug_de(r["prova"])
        if s is None:
            print("sem prova:", r["codigo"], r["prova"])
            continue
        r["ano"] = (re.search(r"\b(20\d\d)\b", r["prova"]) or [None, ""])[1]
        por.setdefault(s, []).append(r)
    resumo, MD_ = [], MD
    MD_.mkdir(exist_ok=True)
    for slug, qs in sorted(por.items()):
        bruto = {"qc": slug, "q": [{"c": r["codigo"], "u": r["uuid"], "t": r["enunciado"]} for r in qs]}
        (PROVAS / slug / "qc-bruto.json").write_text(json.dumps(bruto, ensure_ascii=False), encoding="utf-8")
        prova = (PROVAS / slug / "prova.md").read_text(encoding="utf-8")
        gab = gabarito(slug)
        its, pos = localizar(prova, min(gab))
        casados = casar_mc(prova, pos, list(its), [r for r in qs if len(r["alternativas"]) > 2]) if re.search(r'(?m)^(### )?Questão \d+', prova) else {}
        usados_ = {q["c"] for q in casados.values()}
        livres = {n: t for n, t in its.items() if n not in casados}
        resto = [{"c": r["codigo"], "u": r["uuid"], "t": r["enunciado"]} for r in qs if r["codigo"] not in usados_]
        casados.update(casar(livres, resto))
        (PROVAS / slug / "qc.txt").write_text("".join(f"{n} {q['c']} {q['u']}\n" for n, q in sorted(casados.items())), encoding="utf-8")
        gab = gabarito(slug)
        num_de = {q["c"]: n for n, q in casados.items()}
        for r in qs:
            n = num_de.get(r["codigo"])
            ce = [a.lower() for a in r["alternativas"]] == ["certo", "errado"]
            letra = None
            if n is not None:
                g = gab.get(n)
                if g == "X":
                    letra = "anulada"
                elif ce:
                    letra = {"C": "Certo", "E": "Errado"}.get(g)
                else:
                    alts = alternativas_caderno(prova, pos, n)
                    # a letra do gabarito é a do caderno; confere se o texto bate com o do Qconcursos
                    letra = g
                    r["_ordem_qc"] = {letra_caderno(limpa_alt(a), alts): i for i, a in enumerate(r["alternativas"])}
            r["_n"], r["_g"] = n, letra
            resumo.append({"codigo": r["codigo"], "slug": slug, "n": n, "gabarito": letra})
            linhas = [f"# {r['codigo']}", "",
                      f"- **URL:** https://www.qconcursos.com/questoes-de-concursos/questoes/{r['uuid']}",
                      f"- **Assuntos:** {', '.join(a.strip(' ,') for a in r['assuntos'])}",
                      f"- **Ano:** {r['ano']}", f"- **Banca:** {r['banca']}", f"- **Órgão:** {r['orgao']}",
                      f"- **Prova:** {r['prova']}", "", "## Enunciado", "", r["enunciado"], "", "## Alternativas", ""]
            if ce:
                linhas += ["- Certo", "- Errado"]
            else:
                linhas += [f"- **{'ABCDE'[i]})** {limpa_alt(t)}" for i, t in enumerate(r["alternativas"])]
            linhas += ["", "## Gabarito oficial (definitivo)", ""]
            if n is None:
                linhas.append("*(questão não localizada no caderno oficial; confira em questoes/provas)*")
            else:
                ref = f"questão {n} do caderno [questoes/provas/{slug}](provas/{slug}/prova.md)"
                if letra == "anulada":
                    linhas.append(f"**Anulada** ({ref}).")
                elif ce:
                    linhas.append(f"**{letra}** ({ref}).")
                else:
                    ordem = r.get("_ordem_qc", {})
                    ach = ordem.get(letra)
                    extra = f" (no Qconcursos aparece como {'ABCDE'[ach]})" if ach is not None and 'ABCDE'[ach] != letra else ""
                    linhas.append(f"**Letra {letra}** do caderno oficial{extra} ({ref}).")
            (MD_ / f"{r['codigo']}.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")
        print(f"{slug}: {len(qs)} questões, {len(casados)} ligadas ao caderno")
    (Q / "pos2023.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=1), encoding="utf-8")
    sem = [x["codigo"] for x in resumo if x["n"] is None]
    print("total", len(resumo), "sem caderno", len(sem), sem)


if __name__ == "__main__":
    main()
