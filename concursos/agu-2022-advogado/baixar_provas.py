"""Baixa do Cebraspe a prova objetiva e o gabarito oficial definitivo de cada prova
listada em PROVAS e converte os dois para Markdown.

Saída: questoes/provas/<slug>/{prova.pdf, prova.md, gabarito.pdf, gabarito.md}
Fonte: cdn.cebraspe.org.br (site oficial da banca). Arquivos já baixados não são baixados de novo.

Uso:  python baixar_provas.py            (rodar na pasta do concurso)
      python baixar_provas.py pge-es-2025  (só uma prova)
"""
import re
import sys
import urllib.request
from pathlib import Path

import pymupdf

AQUI = Path(__file__).resolve().parent
DEST = AQUI / "questoes" / "provas"
CDN = "https://cdn.cebraspe.org.br/concursos/"

# slug: (título, url da prova, url do gabarito definitivo, página do concurso)
PROVAS = {
    "agu-2002-advogado": ("Cebraspe – AGU – Advogado da União (aplicação 23/11/2002)",
        CDN + "_antigos/2003/agu/Arquivos/AGU_OBJETIVA.PDF",
        CDN + "_antigos/2003/agu/Arquivos/AGU_ADVOGADO_GAB_DEFINITIVO.PDF",
        CDN + "_antigos/2003/agu"),
    "agu-2004-advogado": ("Cebraspe – AGU – Advogado da União 2004 (caderno Alfa)",
        CDN + "_antigos/2005/aguadv2004/arquivos/ADVOG_OBJET_ALFA.PDF",
        CDN + "_antigos/2005/aguadv2004/arquivos/GAB_DEFINITIVO.PDF",
        CDN + "_antigos/2005/aguadv2004"),
    "agu-2009-advogado": ("Cebraspe – AGU – Advogado da União (concurso 2008; prova 2009)",
        CDN + "_antigos/2008/AGUADV2008/arquivos/AGU08_001_1.pdf",
        CDN + "_antigos/2008/AGUADV2008/arquivos/AGU08_Gab_Definitivo_001_1.PDF",
        CDN + "_antigos/2008/AGUADV2008"),
    "agu-2012-advogado": ("Cebraspe – AGU – Advogado da União 2012",
        CDN + "AGU_2012_ADV/arquivos/AGU12_001_01.pdf",
        CDN + "AGU_2012_ADV/arquivos/Gab_Definitivo_AGU12_001_01.PDF",
        CDN + "AGU_2012_ADV"),
    "agu-2015-advogado": ("Cebraspe – AGU – Advogado da União 2015",
        CDN + "AGU_15_ADV/arquivos/187AGU_001_01.pdf",
        CDN + "AGU_15_ADV/arquivos/Gab_Definitivo_187AGU_001_01.pdf",
        "https://www.cebraspe.org.br/concursos/AGU_15_ADV"),
    "agu-2023-advogado": ("Cebraspe – AGU – Advogado da União (edital 2022; prova 2023)",
        CDN + "AGU_22_ADVOGADO/arquivos/804_AGU_ADVOGADO_001_01.PDF",
        CDN + "AGU_22_ADVOGADO/arquivos/GAB_DEFINITIVO_804_AGU_ADVOGADO_001_01.PDF",
        "https://www.cebraspe.org.br/concursos/AGU_22_ADVOGADO"),
    "agu-2023-procurador-fazenda": ("Cebraspe – AGU – Procurador da Fazenda Nacional (edital 2022; prova 2023)",
        CDN + "AGU_22_PROCURADOR_FAZENDA/arquivos/805_AGU_PFN_001_01.PDF",
        CDN + "AGU_22_PROCURADOR_FAZENDA/arquivos/GAB_DEFINITIVO_805_AGU_PFN_001_01.PDF",
        "https://www.cebraspe.org.br/concursos/AGU_22_PROCURADOR_FAZENDA"),
    "agu-2023-procurador-federal": ("Cebraspe – AGU – Procurador Federal (edital 2022; prova 2023)",
        CDN + "AGU_22_PROCURADOR_FEDERAL/arquivos/806_AGU_PF_001_01.PDF",
        CDN + "AGU_22_PROCURADOR_FEDERAL/arquivos/GAB_DEFINITIVO_806_AGU_PF_001_01.PDF",
        "https://www.cebraspe.org.br/concursos/AGU_22_PROCURADOR_FEDERAL"),
    "mpba-2023-promotor": ("Cebraspe – MP/BA – Promotor de Justiça Substituto 2023",
        CDN + "MP_BA_23_PROMOTOR/arquivos/853_MPBA_PROMOTOR_OBJ_001_01.PDF",
        CDN + "MP_BA_23_PROMOTOR/arquivos/GAB_DEFINITIVO_853_MPBA_PROMOTOR_OBJ_001_01.PDF",
        "https://www.cebraspe.org.br/concursos/MP_BA_23_PROMOTOR"),
    "pge-pa-2023": ("Cebraspe – PGE/PA – Procurador do Estado 2023",
        CDN + "PGE_PA_23_PROCURADOR/arquivos/885_PGE_PA_PROC_OBJ_001_01.PDF",
        CDN + "PGE_PA_23_PROCURADOR/arquivos/GAB_DEFINITIVO_885_PGE_PA_PROC_OBJ_001_01.PDF",
        "https://www.cebraspe.org.br/concursos/PGE_PA_23_PROCURADOR"),
    "pge-rr-2023": ("Cebraspe – PGE/RR – Procurador do Estado 2023",
        CDN + "PGE_RR_23_PROCURADOR/arquivos/831_PGE_RR_001_01.PDF",
        CDN + "PGE_RR_23_PROCURADOR/arquivos/GAB_DEFINITIVO_831_PGE_RR_001_01.PDF",
        "https://www.cebraspe.org.br/concursos/PGE_RR_23_PROCURADOR"),
    "pge-se-2023": ("Cebraspe – PGE/SE – Procurador do Estado 2023",
        CDN + "PGE_SE_23_PROCURADOR/arquivos/898_PGE_SE_001_01.PDF",
        CDN + "PGE_SE_23_PROCURADOR/arquivos/GAB_DEFINITIVO_898_PGE_SE_001_01.PDF",
        "https://www.cebraspe.org.br/concursos/PGE_SE_23_PROCURADOR"),
    "pge-pr-2024": ("Cebraspe – PGE/PR – Procurador do Estado 2024",
        CDN + "PGE_PR_24_PROCURADOR/arquivos/007_PGEPR_001_01.PDF",
        CDN + "PGE_PR_24_PROCURADOR/arquivos/GAB_DEFINITIVO_007_PGEPR_001_01.PDF",
        "https://www.cebraspe.org.br/concursos/PGE_PR_24_PROCURADOR"),
    "pgm-cuiaba-2024": ("Cebraspe – PGM Cuiabá – Procurador do Município 2024",
        CDN + "PGM_CUIABA_24_PROCURADOR/arquivos/983_PGM_CUIABA_001_01.PDF",
        CDN + "PGM_CUIABA_24_PROCURADOR/arquivos/GAB_DEFINITIVO_983_PGM_CUIABA_001_01.PDF",
        "https://www.cebraspe.org.br/concursos/PGM_CUIABA_24_PROCURADOR"),
    "pgm-aracaju-2024": ("Cebraspe – PGM Aracaju – Procurador do Município (edital 2024; Qconcursos: 2025)",
        CDN + "PGM_ARACAJU_24_PROCURADOR/arquivos/037_PGMARACAJU_001_01.PDF",
        CDN + "PGM_ARACAJU_24_PROCURADOR/arquivos/Gab_Definitivo_037_PGMARACAJU_001_01.PDF",
        "https://www.cebraspe.org.br/concursos/PGM_ARACAJU_24_PROCURADOR"),
    "tce-pr-2024-auditor-juridica": ("Cebraspe – TCE/PR – Auditor de Controle Externo, área jurídica (cargo 6) 2024",
        CDN + "TCE_PR_24_AUDITOR/arquivos/990_TCEPR_006_01.PDF",
        CDN + "TCE_PR_24_AUDITOR/arquivos/GAB_DEFINITIVO_990_TCEPR_006_01.PDF",
        "https://www.cebraspe.org.br/concursos/TCE_PR_24_AUDITOR"),
    "pge-es-2025": ("Cebraspe – PGE/ES – Procurador do Estado 2025",
        CDN + "PGE_ES_25_PROCURADOR/arquivos/B74D957199F41F1F09471843AFEE009AE57464FCB4EF02AA9684E2E2206FD832.pdf",
        CDN + "PGE_ES_25_PROCURADOR/arquivos/C3001B6627B2DCD5570E3B4D81F8EE9EAA61CF242C6ACA67E628218EE69625F1.pdf",
        "https://www.cebraspe.org.br/concursos/PGE_ES_25_PROCURADOR"),
    "camara-boa-vista-2025-procurador": ("Cebraspe – Câmara Municipal de Boa Vista – Procurador (edital 2025; Qconcursos: 2026)",
        CDN + "CAMARA_MUNICIPAL_BOAVISTA_25/arquivos/3967D9EEFF7AEDFAEE38E160948D12514F4E6C8DABB5752808482751CB14D038.pdf",
        CDN + "CAMARA_MUNICIPAL_BOAVISTA_25/arquivos/D0D6BF85BDB4817E74D076493918011763D8B535EEBAC62CD9BDF271A046145C.pdf",
        "https://www.cebraspe.org.br/concursos/CAMARA_MUNICIPAL_BOAVISTA_25"),
    "pge-al-2026": ("Cebraspe – PGE/AL – Procurador do Estado 2026",
        CDN + "PGE_AL_26/arquivos/E30405D8FA2DE9B7FB3214F56781A2A33187C7F96567C12916CEF4940FDB29AC.pdf",
        CDN + "PGE_AL_26/arquivos/43C3F343C215B3BCA4EC0F173722CF4F373EF03D9FE757A0EED8F48A7869A341.pdf",
        "https://www.cebraspe.org.br/concursos/PGE_AL_26"),
    "pgm-porto-velho-2026": ("Cebraspe – Prefeitura de Porto Velho – Procurador do Município 2026",
        CDN + "PREF_PORTO_VELHO_26_PROCURADOR/arquivos/D7D0156B9F8B9FE194A27B7538F9CF7BDC768DB52C70EB6B1DC59DCAE4812033.pdf",
        CDN + "PREF_PORTO_VELHO_26_PROCURADOR/arquivos/1BE27D4EA11F046AAA86501155F9A0AC9B37440CEC17AFA0FD69121A61D21C10.pdf",
        "https://www.cebraspe.org.br/concursos/PREF_PORTO_VELHO_26_PROCURADOR"),
    "pc-df-2026-delegado": ("Cebraspe – PC/DF – Delegado de Polícia 2026 (caderno com gabarito preliminar e justificativas)",
        None,  # nome do arquivo lido da API do Cebraspe (_pc_df_prova)
        CDN + "PC_DF_26_DELEGADO/arquivos/793E15AB2B5B357F2DD614A0ACAEE093B9DFE97618931164855D005CDFF89841.pdf",
        "https://www.cebraspe.org.br/concursos/PC_DF_26_DELEGADO"),

    # --- Constitucional, 2024+, cargos jurídicos de nível AGU (filtro Qconcursos) ---
    "tcdf-2024-procurador": ("Cebraspe – TC/DF – Procurador do MP de Contas 2024",
        CDN + "TC_DF_24_PROCURADOR/arquivos/013_TCDF_PROCURADOR_001_01.PDF",
        CDN + "TC_DF_24_PROCURADOR/arquivos/GAB_DEFINITIVO_013_TCDF_PROCURADOR_001_01.PDF",
        "https://www.cebraspe.org.br/concursos/TC_DF_24_PROCURADOR"),
    "camara-maceio-2024-procurador": ("Cebraspe – Câmara de Maceió – Procurador Legislativo (cargo 3) 2024",
        CDN + "CAMARA_MUNICIPAL_MACEIO_24/arquivos/972_CAMARA_MACEIO_003_01.PDF",
        CDN + "CAMARA_MUNICIPAL_MACEIO_24/arquivos/GAB_DEFINITIVO_972_CAMARA_MACEIO_003_01.PDF",
        "https://www.cebraspe.org.br/concursos/CAMARA_MUNICIPAL_MACEIO_24"),
    "dpe-ac-2024-defensor": ("Cebraspe – DPE/AC – Defensor Público 2024",
        CDN + "DPE_AC_24_DEFENSOR/arquivos/965_DPE_AC_001_01.PDF",
        CDN + "DPE_AC_24_DEFENSOR/arquivos/GAB_DEFINITIVO_965_DPE_AC_001_01.PDF",
        "https://www.cebraspe.org.br/concursos/DPE_AC_24_DEFENSOR"),
    "pge-rn-2024-procurador": ("Cebraspe – PGE/RN – Procurador do Estado (edital 2023; prova 2024)",
        CDN + "PGE_RN_23_PROCURADOR/arquivos/932_PGE_RN_PROCURADOR_001_01.PDF",
        CDN + "PGE_RN_23_PROCURADOR/arquivos/GAB_DEFINITIVO_932_PGE_RN_PROCURADOR_001_01.PDF",
        "https://www.cebraspe.org.br/concursos/PGE_RN_23_PROCURADOR"),
    "pc-pe-2024-delegado": ("Cebraspe – PC/PE – Delegado de Polícia (edital 2023; prova 2024; caderno com gabarito preliminar e justificativas)",
        CDN + "PC_PE_23/arquivos/MATRIZ_955PC_PE_DELEGADO001_00_COM_JUSTIFICATIVAS_ATUALIZADO.PDF",
        CDN + "PC_PE_23/arquivos/GAB_DEFINITIVO_MATRIZ_955PC_PE_DELEGADO001_00.PDF",
        "https://www.cebraspe.org.br/concursos/PC_PE_23"),
    "pgm-camacari-2024-procurador": ("Cebraspe – Prefeitura de Camaçari – Procurador do Município (cargo 33; edital 2023; Qconcursos: 2024)",
        CDN + "PREF_CAMACARI_BA_23/arquivos/891_PREF_CAMACARI_033_01.PDF",
        CDN + "PREF_CAMACARI_BA_23/arquivos/GAB_DEFINITIVO_891_PREF_CAMACARI_033_01.PDF",
        "https://www.cebraspe.org.br/concursos/PREF_CAMACARI_BA_23"),
    "pgm-cachoeiro-2024-procurador": ("Cebraspe – Prefeitura de Cachoeiro de Itapemirim – Procurador (conhecimentos específicos) 2024",
        CDN + "PREF_CACHOEIRO_24_PROCURADOR/arquivos/938_PCI_PROCURADOR_001_01.PDF",
        CDN + "PREF_CACHOEIRO_24_PROCURADOR/arquivos/GAB_DEFINITIVO_938_PCI_PROCURADOR_001_01.PDF",
        "https://www.cebraspe.org.br/concursos/PREF_CACHOEIRO_24_PROCURADOR"),
    "pgm-mossoro-2024-procurador": ("Cebraspe – Prefeitura de Mossoró – Procurador do Município (cargo 8) 2024",
        CDN + "PREF_MOSSORO_RN_24/arquivos/967_PREF_MOSSORO_PROCURADOR_008_01.PDF",
        CDN + "PREF_MOSSORO_RN_24/arquivos/GAB_DEFINITIVO_967_PREF_MOSSORO_PROCURADOR_008_01.PDF",
        "https://www.cebraspe.org.br/concursos/PREF_MOSSORO_RN_24"),
    "pgm-andradina-2025-procurador": ("Cebraspe – Prefeitura de Andradina – Procurador Jurídico (conhecimentos específicos) 2025",
        CDN + "PREF_ANDRADINA_25_PROCURADOR/arquivos/104_PREFANDRADINA_001_01.pdf",
        CDN + "PREF_ANDRADINA_25_PROCURADOR/arquivos/F1AC3EFA263CFC167B07268E8E0B3E87A9B72D3C30A96B221AE999FDD636C34F.pdf",
        "https://www.cebraspe.org.br/concursos/PREF_ANDRADINA_25_PROCURADOR"),
    "pf-2025-delegado": ("Cebraspe – Polícia Federal – Delegado de Polícia Federal (conhecimentos específicos, cargo 1) 2025",
        CDN + "PF_25/arquivos/106_PF_001_01.pdf",
        CDN + "PF_25/arquivos/D202E48A0B1EBF5039E398F0B49D0186DD625DFF53498E36EE4D88DE4501E3A8.pdf",
        "https://www.cebraspe.org.br/concursos/PF_25"),
    "pge-pi-2025-procurador": ("Cebraspe – PGE/PI – Procurador do Estado Substituto 2025",
        CDN + "PGE_PI_25/arquivos/092_PGEPI_001_01.pdf",
        CDN + "PGE_PI_25/arquivos/Gab_Definitivo_092_PGEPI_001_01.pdf",
        "https://www.cebraspe.org.br/concursos/PGE_PI_25"),
    "pc-ce-2025-delegado": ("Cebraspe – PC/CE – Delegado de Polícia Civil 2025",
        CDN + "PC_CE_25_DELEGADO/arquivos/084_PC_CE_001_01.pdf",
        CDN + "PC_CE_25_DELEGADO/arquivos/Gab_Definitivo_084_PC_CE_001_01.pdf",
        "https://www.cebraspe.org.br/concursos/PC_CE_25_DELEGADO"),
    "pc-ma-2026-delegado": ("Cebraspe – PC/MA – Delegado de Polícia Civil 2026",
        CDN + "PC_MA_26_DELEGADO/arquivos/656D00BAE831C932D2309E85E6891E3D78938C176E115A3AFEEF23B66F3D607E.pdf",
        CDN + "PC_MA_26_DELEGADO/arquivos/BEC521E94B711EE3ACE839AA60BE52A99AE00C5BAF32FD73CCF3E3499BD291A1.pdf",
        "https://www.cebraspe.org.br/concursos/PC_MA_26_DELEGADO"),

    # --- FGV (bancas de perfil semelhante), questões para tópicos sem questão ---
    "fgv-aleto-2024-procurador": ("FGV – ALE-TO – Procurador Jurídico 2024 (caderno tipo 1)",
        "https://conhecimento.fgv.br/sites/default/files/concursos/procurador-juridicocns100-tipo-1.pdf",
        "https://conhecimento.fgv.br/sites/default/files/concursos/aletoprocurador2024_gabarito_definitivo_das1ca64.pdf",
        "https://conhecimento.fgv.br/concursos/aleto/2"),
    "fgv-trf6-2025-juiz": ("FGV – TRF 6ª Região – Juiz Federal Substituto 2025 (caderno tipo 1)",
        "https://conhecimento.fgv.br/sites/default/files/concursos/trf6-jf-t1.pdf",
        "https://conhecimento.fgv.br/sites/default/files/concursos/trf6-juiz-substituto-gabarito-definitivo-v3-1.pdf",
        "https://conhecimento.fgv.br/concursos/trf6"),
    "fgv-alerj-2026-procurador": ("FGV – ALERJ – Procurador Legislativo (edital 2025; Qconcursos: 2026; caderno tipo 1)",
        "https://conhecimento.fgv.br/sites/default/files/concursos/procurador-legislativo-1-cns301-tipo-1.pdf",
        "https://conhecimento.fgv.br/sites/default/files/concursos/procurador-alerj-gabarito-definitivo.pdf",
        "https://conhecimento.fgv.br/concursos/alerj2025/2"),
    "fgv-pcpi-2026-delegado": ("FGV – PC-PI – Delegado de Polícia Civil (edital 2025; Qconcursos: 2026; caderno tipo 1)",
        "https://conhecimento.fgv.br/sites/default/files/concursos/delegado-de-policia-cns100-tipo-1.pdf",
        "https://conhecimento.fgv.br/sites/default/files/concursos/pcpi-delegado-gabarito-definitivo.pdf",
        "https://conhecimento.fgv.br/concursos/pcpi25/1"),
    "fgv-pmvitoria-2024-procurador": ("FGV – Prefeitura de Vitória – Procurador Municipal 2024 (caderno tipo 1)",
        "https://conhecimento.fgv.br/sites/default/files/concursos/procuradorprocurador-tipo-1.pdf",
        "https://conhecimento.fgv.br/sites/default/files/concursos/procvitoria2024_definitivo.pdf",
        "https://conhecimento.fgv.br/concursos/prefvitoria/4"),
    "fcc-pgeto-2025-procurador": ("FCC – PGE-TO – Procurador do Estado 2025 (cópia do Qconcursos; gabarito preliminar; texto do caderno ilegível na conversão)",
        "https://arquivos.qconcursos.com/prova/arquivo_prova/140858/fcc-2025-pge-to-procurador-do-estado-do-tocantins-prova.pdf",
        "https://arquivos.qconcursos.com/prova/arquivo_gabarito/140858/fcc-2025-pge-to-procurador-do-estado-do-tocantins-gabarito.pdf",
        "https://www.qconcursos.com/questoes-de-concursos/provas/fcc-2025-pge-to-procurador-do-estado-do-tocantins"),
    "fgv-alpr-2024-procurador": ("FGV – AL-PR – Procurador 2024 (cópia do Qconcursos; gabarito preliminar)",
        "https://arquivos.qconcursos.com/prova/arquivo_prova/106487/fgv-2024-al-pr-procurador-prova.pdf",
        "https://arquivos.qconcursos.com/prova/arquivo_gabarito/106487/fgv-2024-al-pr-procurador-gabarito.pdf",
        "https://www.qconcursos.com/questoes-de-concursos/provas/fgv-2024-al-pr-procurador"),
    "fgv-pmcaraguatatuba-2024-procurador": ("FGV – Prefeitura de Caraguatatuba – Procurador 2024 (cópia do Qconcursos)",
        "https://arquivos.qconcursos.com/prova/arquivo_prova/102160/fgv-2024-prefeitura-de-caraguatatuba-sp-procurador-prova.pdf",
        "https://arquivos.qconcursos.com/prova/arquivo_gabarito/102160/fgv-2024-prefeitura-de-caraguatatuba-sp-procurador-gabarito.pdf",
        "https://www.qconcursos.com/questoes-de-concursos/provas/fgv-2024-prefeitura-de-caraguatatuba-sp-procurador"),
    "fgv-mpgo-2024-promotor": ("FGV – MP-GO – Promotor de Justiça Substituto (edital 2023; Qconcursos: 2024; caderno tipo 1)",
        "https://conhecimento.fgv.br/sites/default/files/concursos/promotor-de-justica-substitutocns001-tipo-1.pdf",
        "https://conhecimento.fgv.br/sites/default/files/concursos/comissaodeconcurso_comunicado-n.-11.pdf",
        "https://conhecimento.fgv.br/concursos/mpgo23"),
}


def baixar(url: str, destino: Path) -> bool:
    if destino.exists() and destino.stat().st_size > 0:
        return True
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            dados = r.read()
    except Exception as e:  # noqa: BLE001
        print(f"  ERRO ao baixar {url}: {e}")
        return False
    if not dados.startswith(b"%PDF"):
        print(f"  ERRO: {url} não devolveu PDF")
        return False
    destino.write_bytes(dados)
    return True


def texto_pdf(pdf: Path) -> list[str]:
    with pymupdf.open(pdf) as doc:
        return [p.get_text("text") for p in doc]


def limpar(t: str) -> str:
    t = t.replace("­", "").replace("", "•")
    # provas antigas (2004) numeram os itens numa fonte em que o dígito d vem como chr(0x12 + d)
    t = re.sub(r"[\x12-\x1b]+", lambda m: "".join(str(ord(c) - 0x12) for c in m.group()), t)
    linhas = [l.rstrip() for l in t.splitlines()]
    out, buf = [], ""
    for l in linhas:
        s = l.strip()
        if not s:
            if buf:
                out.append(buf)
                buf = ""
            out.append("")
            continue
        # junta linhas quebradas no meio da frase
        if buf and not re.match(r"^(Questão|QUESTÃO|Item|[A-E]\s|[IVX]+\s|\d+\s*$|\d+\s)", s) and not buf.endswith((".", ":", "?", ";")):
            buf += " " + s
        else:
            if buf:
                out.append(buf)
            buf = s
    if buf:
        out.append(buf)
    md = "\n".join(out)
    return re.sub(r"\n{3,}", "\n\n", md).strip()


def prova_md(slug, titulo, url, pagina, pdf: Path) -> str:
    paginas = texto_pdf(pdf)
    corpo = "\n\n".join(f"<!-- página {i} -->\n\n{limpar(t)}" for i, t in enumerate(paginas, 1))
    corpo = re.sub(r"(?m)^(Questão|QUESTÃO)\s+(\d+)\s*$", r"### Questão \2", corpo)
    return (f"# {titulo} – prova objetiva\n\n"
            f"- Fonte oficial: [{url.rsplit('/', 1)[-1]}]({url}) · [página do concurso]({pagina})\n"
            f"- Conversão automática do PDF (texto extraído). Em caso de dúvida, vale o PDF ao lado.\n\n{corpo}\n")


RESP = {"A", "B", "C", "D", "E", "X", "+", "*"}


def gabarito_pares(pdf: Path) -> list[tuple[str, str]]:
    """Lê a grade do gabarito pela posição das palavras: cada resposta (A–E, C/E, X, +)
    é ligada ao número de questão mais próximo na linha de cabeçalho logo acima dela.
    Quando várias respostas caem sob o mesmo número (provas antigas com itens por questão),
    viram n.1, n.2… na ordem vertical."""
    pares = []
    with pymupdf.open(pdf) as doc:
        for pg in doc:
            words = pg.get_text("words")  # x0, y0, x1, y1, texto, ...
            nums = [(w[4], (w[0] + w[2]) / 2, (w[1] + w[3]) / 2) for w in words if re.fullmatch(r"\d{1,3}", w[4])]
            # linhas de cabeçalho: 5+ números na mesma altura
            linhas = {}
            for t, x, y in nums:
                linhas.setdefault(round(y / 3), []).append((t, x, y))
            cab = [l for l in linhas.values() if len(l) >= 5]
            if not cab:
                continue
            cab_y = sorted({round(sum(p[2] for p in l) / len(l), 1) for l in cab})
            por_linha = {y: [p for l in cab for p in l if abs(sum(q[2] for q in l) / len(l) - y) < 0.5] for y in cab_y}
            # se a numeração recomeça (outro caderno/cargo no mesmo PDF), fica só o primeiro bloco
            fim = None
            for i, cy in enumerate(cab_y):
                if i and any(p[0] == "1" for p in por_linha[cy]):
                    fim = cy
                    break
            if fim is not None:
                cab_y = [cy for cy in cab_y if cy < fim]
                words = [w for w in words if (w[1] + w[3]) / 2 < fim - 5]
            sob = {}
            for w in words:
                for tok in w[4].split():
                    if tok not in RESP:
                        continue
                    x, y = (w[0] + w[2]) / 2, (w[1] + w[3]) / 2
                    acima = [cy for cy in cab_y if cy < y]
                    if not acima:
                        continue
                    cy = max(acima)
                    if y - cy > 120:  # longe demais de um cabeçalho: legenda, não resposta
                        continue
                    n = min(por_linha[cy], key=lambda p: abs(p[1] - x))
                    if abs(n[1] - x) > 25:
                        continue
                    sob.setdefault((cy, n[1], n[0]), []).append((y, tok))
            for (cy, nx, n), rs in sorted(sob.items()):
                rs.sort()
                if len(rs) == 1:
                    pares.append((n, rs[0][1]))
                else:
                    pares += [(f"{n}.{i}", r) for i, (_, r) in enumerate(rs, 1)]
    def chave(p):
        a, _, b = p[0].partition(".")
        return (int(a), int(b or 0))
    vistos, out = set(), []
    for p in sorted(pares, key=chave):
        if p[0] != "0" and p[0] not in vistos:
            vistos.add(p[0])
            out.append(p)
    return out


def gabarito_md(slug, titulo, url, pagina, pdf: Path) -> str:
    txt = "\n".join(texto_pdf(pdf))
    pares = gabarito_pares(pdf)
    cab = (f"# {titulo} – gabarito oficial definitivo\n\n"
           f"- Fonte oficial: [{url.rsplit('/', 1)[-1]}]({url}) · [página do concurso]({pagina})\n"
           f"- X ou + = anulada. Tabela lida da posição das respostas no PDF; confira no PDF em caso de dúvida.\n\n")
    if len(pares) >= 20:
        linhas = ["| Questão | Gabarito |", "|---|---|"] + [f"| {n} | {g} |" for n, g in pares]
        return cab + "\n".join(linhas) + "\n\n<details><summary>Texto extraído do PDF</summary>\n\n```\n" + txt.strip() + "\n```\n</details>\n"
    return cab + "Tabela não reconhecida automaticamente; texto extraído do PDF:\n\n```\n" + txt.strip() + "\n```\n"


def main():
    alvo = sys.argv[1:] or list(PROVAS)
    for slug in alvo:
        titulo, up, ug, pagina = PROVAS[slug]
        if up is None:
            up = PC_DF_PROVA
        pasta = DEST / slug
        pasta.mkdir(parents=True, exist_ok=True)
        print(slug)
        if baixar(up, pasta / "prova.pdf"):
            (pasta / "prova.md").write_text(prova_md(slug, titulo, up, pagina, pasta / "prova.pdf"), encoding="utf-8")
        if baixar(ug, pasta / "gabarito.pdf"):
            (pasta / "gabarito.md").write_text(gabarito_md(slug, titulo, ug, pagina, pasta / "gabarito.pdf"), encoding="utf-8")
    indice()


def indice():
    """questoes/provas/README.md: lista das provas baixadas, com links locais e oficiais."""
    linhas = ["# Provas oficiais e gabaritos definitivos", "",
              "Cadernos de prova objetiva e gabaritos oficiais definitivos baixados do site do Cebraspe "
              "(`python baixar_provas.py`). Os .md são conversão automática do PDF; em caso de dúvida vale o PDF. "
              "Nas provas de múltipla escolha, cite a **letra do caderno oficial** (o Qconcursos embaralha as alternativas).", "",
              "| Prova | Caderno | Gabarito definitivo | Oficial (PDF) |", "|---|---|---|---|"]
    for slug, (titulo, up, ug, pagina) in PROVAS.items():
        if up is None:
            up = PC_DF_PROVA
        if not (DEST / slug / "prova.md").exists():
            continue
        linhas.append(f"| {titulo} | [prova.md]({slug}/prova.md) | [gabarito.md]({slug}/gabarito.md) | "
                      f"[caderno]({up}) · [gabarito]({ug}) · [concurso]({pagina}) |")
    (DEST / "README.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")


PC_DF_PROVA = ""  # definido abaixo a partir da API do Cebraspe


def _pc_df_prova() -> str:
    import json
    with urllib.request.urlopen("https://apis.cebraspe.org.br/cebraspe/eventos/PC_DF_26_DELEGADO", timeout=60) as r:
        d = json.load(r)
    for a in d.get("arquivosGabarito") or []:
        if a["descricaoArquivo"].upper().startswith("PROVA OBJETIVA (P1)"):
            return CDN + "PC_DF_26_DELEGADO/arquivos/" + a["nomeArquivo"]
    return ""


if __name__ == "__main__":
    PC_DF_PROVA = _pc_df_prova()
    main()
