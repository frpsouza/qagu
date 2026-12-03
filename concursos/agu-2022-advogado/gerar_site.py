"""Gera a versão HTML (GitHub Pages) do plano: docs/ na raiz do projeto.

- Converte os .md listados em PAGINAS com pandoc (página única, CSS embutido, sumário).
- Troca cada código Q####### por um link para a questão no Qconcursos
  (mapa em questoes/links-*.txt: "Q####### <id da URL>").
- Reescreve links entre os .md para as páginas .html geradas.

Uso:  python gerar_site.py            (rodar na pasta do concurso)
"""
import html as html_mod
import re
from datetime import datetime
import subprocess
from pathlib import Path

import juris_popup
import leis_popup
import links_cadernos

AQUI = Path(__file__).resolve().parent
SAIDA = AQUI.parents[1] / "docs"
QC = "https://www.qconcursos.com/questoes-de-concursos/questoes/"

# (arquivo .md, nome do .html, título curto para o menu)
PAGINAS = [
    ("plano/direito-constitucional.md", "direito-constitucional.html", "Direito Constitucional"),
    ("plano/direito-administrativo.md", "direito-administrativo.html", "Direito Administrativo"),
    ("edital/conteudo-programatico.md", "conteudo-programatico.html", "Conteúdo programático"),
    ("banca.md", "banca.html", "Banca"),
    ("questoes/provas/README.md", "provas.html", "Provas oficiais"),
]


# prefixo dos módulos de cada disciplina -> página do plano no menu (destacada quando se está num módulo)
DISCIPLINAS = {
    "constitucional-m": "direito-constitucional.html",
    "administrativo-m": "direito-administrativo.html",
}


def disciplina(html: str) -> str | None:
    """Prefixo da disciplina se a página for um módulo (constitucional-m01.html etc.), senão None."""
    return next((p for p in DISCIPLINAS if html.startswith(p)), None)


def arquivos_modulos() -> list[Path]:
    return [f for p in DISCIPLINAS for f in sorted((AQUI / "plano").glob(f"{p}*.md"))]


def modulos() -> list[tuple[str, str, str]]:
    """Módulos dos planos (plano/<disciplina>-mNN.md): páginas próprias, fora do menu de cima."""
    res = []
    for f in arquivos_modulos():
        tit = f.read_text(encoding="utf-8").split("\n", 1)[0].lstrip("# ").strip()
        res.append((f"plano/{f.name}", f.stem + ".html", tit))
    return res

CSS = """
:root{color-scheme:light;--bg:#fbfaf7;--fg:#1f2328;--mut:#5b6370;--ac:#8a3b12;--line:#e3ded4;--card:#fff;--code:#f2efe8;--enun:#1f4e8c;--enunbar:#a9c1e2;--nota:#8a919d}
:root[data-tema=intermediario]{color-scheme:dark;--bg:#2b3038;--fg:#e4e6eb;--mut:#b0b6c2;--ac:#f2b07a;--line:#434a55;--card:#353b45;--code:#3a414c;--enun:#a9cdf2;--enunbar:#4a6586;--nota:#8a93a1}
:root[data-tema=escuro]{color-scheme:dark;--bg:#0c0d10;--fg:#ececec;--mut:#a3a9b5;--ac:#f3a872;--line:#24272d;--card:#131519;--code:#1a1d22;--enun:#a2c6f4;--enunbar:#34507a;--nota:#707989}
:root[data-tema=sepia]{--bg:#f4ecd8;--fg:#433422;--mut:#7a6a55;--ac:#8a3b12;--line:#dccfb2;--card:#faf4e6;--code:#ebe0c8;--enun:#5a3d1e;--enunbar:#c9ae84;--nota:#a08f74}
@media (prefers-color-scheme:dark){:root:not([data-tema]){color-scheme:dark;--bg:#0c0d10;--fg:#ececec;--mut:#a3a9b5;--ac:#f3a872;--line:#24272d;--card:#131519;--code:#1a1d22;--enun:#a2c6f4;--enunbar:#34507a;--nota:#707989}}
.tema,.fonte{background:none;border:1px solid var(--line);color:var(--fg);border-radius:6px;padding:.15rem .6rem;cursor:pointer;font:inherit;font-size:.88rem}
.tema:hover,.fonte:hover{border-color:var(--ac);color:var(--ac)}
.fonte{padding:.15rem .45rem}
.nota{color:var(--nota);font-size:.9em}
.passo{display:flex;gap:1rem;font-size:.82rem;margin:-.2rem 0 1rem}
.passo a{color:var(--mut);text-decoration:none;max-width:49%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.passo a:hover{color:var(--ac)}
.passo .prox{margin-left:auto;text-align:right}
.tema{background:var(--card);margin-left:.4rem;padding:.15rem .4rem}
.tema option{background:var(--card);color:var(--fg)}
.controles{display:inline-flex;align-items:center;gap:.3rem}
html{transition:font-size .3s ease}
@media (prefers-reduced-motion:reduce){html{transition:none}}
.barra-tema{position:fixed;top:.6rem;right:1rem;z-index:6}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:1rem/1.6 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
header.site{border-bottom:1px solid var(--line);background:var(--card);position:sticky;top:0;z-index:5}
header.site nav{max-width:1180px;margin:auto;padding:.6rem 1.2rem;display:flex;gap:1.2rem;flex-wrap:wrap;align-items:center}
header.site a{color:var(--fg);text-decoration:none;font-size:.95rem}
header.site a.ativo{color:var(--ac);font-weight:600}
header.site .marca{font-weight:700;margin-right:auto}
.atualizado{max-width:1180px;margin:.6rem auto 0;padding:0 1.2rem;color:var(--mut);font-size:.85rem}
.wrap{max-width:1180px;margin:auto;padding:1.5rem 1.2rem 4rem;display:grid;grid-template-columns:260px 1fr;gap:2.5rem}
#TOC{position:sticky;top:4rem;align-self:start;max-height:calc(100vh - 5rem);overflow:auto;font-size:.86rem;border-right:1px solid var(--line);padding-right:1rem}
#TOC ul{list-style:none;padding-left:.8rem;margin:.2rem 0}
#TOC>ul{padding-left:0}
#TOC a{color:var(--mut);text-decoration:none;display:block;padding:.15rem 0}
#TOC a:hover{color:var(--ac)}
main{min-width:0}
h1{font-size:1.9rem;line-height:1.25;margin:.2rem 0 1rem}
h2{font-size:1.4rem;margin-top:2.6rem;padding-top:.6rem;border-top:2px solid var(--line)}
h3{font-size:1.15rem;margin-top:2.2rem;color:var(--ac)}
a{color:var(--ac)}
blockquote{margin:1rem 0;padding:.7rem 1rem;border-left:4px solid var(--ac);background:var(--card);border-radius:0 6px 6px 0}
blockquote p{margin:.2rem 0}
table{border-collapse:collapse;width:100%;margin:1rem 0;font-size:.92rem;display:block;overflow-x:auto}
th,td{border:1px solid var(--line);padding:.45rem .6rem;text-align:left;vertical-align:top}
th{background:var(--code)}
tbody tr:nth-child(even){background:var(--card)}
code{background:var(--code);padding:.05rem .3rem;border-radius:4px;font-size:.9em}
.enunciado{color:var(--enun);border-left:3px solid var(--enunbar);padding:.1rem 0 .1rem .9rem;margin:.8rem 0}
.enunciado p{margin:.4rem 0}
.gabarito{color:var(--mut);opacity:.55;font-size:.88rem}
.gabarito a{color:inherit}
details.qlista{border:1px solid var(--line);border-radius:6px;margin:.4rem 0;padding:.3rem .8rem;background:var(--card)}
details.qlista>summary{cursor:pointer}
details.qlista[open]>summary{margin-bottom:.6rem;border-bottom:1px solid var(--line);padding-bottom:.4rem}
div.qlista{border:1px solid var(--line);border-radius:6px;margin:.4rem 0;padding:.3rem .8rem;background:var(--card)}
div.qlista>.qprova{margin:-.4rem 0 .6rem;color:var(--mut);font-size:.9rem}
div.qlista>.qtitulo{margin:.2rem 0 .6rem;font-weight:600;border-bottom:1px solid var(--line);padding-bottom:.4rem}
hr{border:0;border-top:1px dashed var(--line);margin:2.2rem 0}
a.q{font-family:ui-monospace,Consolas,monospace;font-weight:600;text-decoration:none;border-bottom:1px dotted var(--ac);white-space:nowrap}
a.q::after{content:" ↗";font-size:.75em}
li strong:first-child{color:var(--fg)}
footer{color:var(--mut);font-size:.85rem;max-width:1180px;margin:auto;padding:0 1.2rem 2rem}
@media (max-width:900px){.wrap{grid-template-columns:1fr}#TOC{position:static;max-height:none;border-right:0;border-bottom:1px solid var(--line);padding-bottom:1rem}}
/* botão flutuante no alto da tela que oculta/mostra o painel superior: fica à direita, logo abaixo do painel
   (--painel-h, medido no script); com o painel oculto, sobe para a borda superior */
.painel-btn{position:fixed;right:max(1rem,env(safe-area-inset-right));top:calc(var(--painel-h,0px) + max(.5rem,env(safe-area-inset-top)));z-index:7;width:2.3rem;height:2.3rem;border-radius:50%;border:1px solid var(--line);background:var(--card);color:var(--ac);box-shadow:0 2px 8px rgba(0,0,0,.22);font-size:1.05rem;font-family:system-ui,sans-serif;line-height:1;padding:0;cursor:pointer;display:grid;place-items:center;opacity:.85}
/* a animação só liga depois da primeira medição, para o botão não descer do topo ao abrir a página */
html.painel-pronto .painel-btn{transition:top .2s ease}
/* segurar o botão (~0,45 s) solta-o para ser arrastado; a posição escolhida fica salva (.livre: left/top no estilo) */
.painel-btn{touch-action:none;-webkit-user-select:none;user-select:none;-webkit-touch-callout:none}
.painel-btn.livre{right:auto;transition:none!important}
.painel-btn.arrastando{transform:scale(1.18);opacity:1;cursor:grabbing;box-shadow:0 6px 18px rgba(0,0,0,.35);border-color:var(--ac);transition:transform .12s ease}
@media (prefers-reduced-motion:reduce){html.painel-pronto .painel-btn{transition:none}}
.painel-btn:hover{opacity:1;border-color:var(--ac)}
.painel-btn:focus-visible{outline:2px solid var(--ac);outline-offset:2px}
html.sem-painel header.site,html.sem-painel .barra-tema{display:none}
html.sem-painel #TOC{top:1rem;max-height:calc(100vh - 2rem)}
@media print{header.site,#TOC,.painel-btn{display:none}.wrap{display:block}a.q::after{content:""}}
"""


# alternância de tema: lê a escolha salva antes de desenhar a página; o botão troca e salva.
# O botão flutuante no alto da tela (🔺 oculta, 🔻 mostra) recolhe o painel superior e lembra a escolha.
TEMA_HEAD = ("<script>(function(){try{var t=localStorage.getItem('tema');"
             "if(t)document.documentElement.dataset.tema=t;var f=localStorage.getItem('fonte');if(f)document.documentElement.style.fontSize=f+'%';"
             "if(localStorage.getItem('painel')==='0')document.documentElement.classList.add('sem-painel')}catch(e){}})();</script>")
# Toque rápido no botão alterna o painel; segurar ~0,45 s solta o botão, que passa a seguir o dedo/mouse
# e fica onde for solto. A posição é salva como fração da tela (vale depois de girar o celular ou redimensionar).
ARRASTE_JS = r"""(function(){
var b=document.querySelector('.painel-btn');if(!b)return;
var ESPERA=450,TOL=8,timer=null,arrastando=false,ultimo=0,ini=null,dx=0,dy=0;
function limitar(x,y){var w=b.offsetWidth,h=b.offsetHeight;
 return[Math.max(4,Math.min(innerWidth-w-4,x)),Math.max(4,Math.min(innerHeight-h-4,y))]}
function pousar(x,y){var p=limitar(x,y);b.classList.add('livre');b.style.left=p[0]+'px';b.style.top=p[1]+'px';return p}
function restaurar(){try{var s=JSON.parse(localStorage.getItem('painel-pos')||'null');
 if(s)pousar(s.x*innerWidth,s.y*innerHeight)}catch(e){}}
restaurar();addEventListener('resize',restaurar);
b.addEventListener('pointerdown',function(e){if(e.button>0)return;
 var r=b.getBoundingClientRect();ini=[e.clientX,e.clientY];dx=e.clientX-r.left;dy=e.clientY-r.top;
 try{b.setPointerCapture(e.pointerId)}catch(_){}
 clearTimeout(timer);timer=setTimeout(function(){arrastando=true;b.classList.add('arrastando');
  if(navigator.vibrate)navigator.vibrate(15)},ESPERA)});
b.addEventListener('pointermove',function(e){if(!ini)return;
 if(arrastando){e.preventDefault();pousar(e.clientX-dx,e.clientY-dy)}
 else if(Math.abs(e.clientX-ini[0])>TOL||Math.abs(e.clientY-ini[1])>TOL){clearTimeout(timer);ini=null}});
// toque/clique sem arrastar alterna o painel já no pointerup (o navegador nem sempre dispara o click
// depois de um arraste); o click que vier em seguida é ignorado e só vale para o teclado (Enter/Espaço)
function fim(e){clearTimeout(timer);var toque=ini&&!arrastando&&e.type==='pointerup';ini=null;
 if(toque){ultimo=Date.now();alternarPainel();return}
 if(!arrastando)return;
 arrastando=false;ultimo=Date.now();b.classList.remove('arrastando');
 var r=b.getBoundingClientRect();
 try{localStorage.setItem('painel-pos',JSON.stringify({x:r.left/innerWidth,y:r.top/innerHeight}))}catch(e){}}
b.addEventListener('pointerup',fim);b.addEventListener('pointercancel',fim);
b.addEventListener('contextmenu',function(e){e.preventDefault()});
b.addEventListener('click',function(e){if(Date.now()-ultimo<700){e.preventDefault();return}alternarPainel()});
})();"""
TEMA_JS = ('<button class="painel-btn" type="button"></button>'
           "<script>var TEMAS=['claro','sepia','intermediario','escuro'];"
           "function temaAtual(){var t=document.documentElement.dataset.tema;"
           "return TEMAS.indexOf(t)>=0?t:(matchMedia('(prefers-color-scheme: dark)').matches?'escuro':'claro')}"
           "function marcarTema(){var t=temaAtual();document.querySelectorAll('.tema').forEach(function(x){x.value=t})}"
           "function definirTema(t){document.documentElement.dataset.tema=t;"
           "try{localStorage.setItem('tema',t)}catch(e){}marcarTema()}"
           "function mudarFonte(d){var f=d?(parseInt(localStorage.getItem('fonte'))||100)+d:100;f=Math.max(70,Math.min(160,f));document.documentElement.style.fontSize=f+'%';try{localStorage.setItem('fonte',f)}catch(e){}}"
           "function marcarPainel(){var o=document.documentElement.classList.contains('sem-painel');"
           "document.querySelectorAll('.painel-btn').forEach(function(b){b.textContent=o?'\u25BC\uFE0E':'\u25B2\uFE0E';"
           "var t=o?'Mostrar o painel superior':'Ocultar o painel superior';b.title=t+' (segure para mover o botão)';b.setAttribute('aria-label',t)})}"
           "function alternarPainel(){var o=document.documentElement.classList.toggle('sem-painel');"
           "try{localStorage.setItem('painel',o?'0':'1')}catch(e){}marcarPainel();medirPainel()}"
           # altura do painel visível (cabeçalho das páginas de módulo ou barra de controles das demais),
           # remedida quando ele muda de tamanho (letra maior, quebra de linha, giro da tela)
           "function painelEl(){return document.querySelector('header.site')||document.querySelector('.barra-tema')}"
           "function medirPainel(){var el=painelEl(),h=0;"
           "if(el&&!document.documentElement.classList.contains('sem-painel'))h=Math.max(0,el.getBoundingClientRect().bottom);"
           "document.documentElement.style.setProperty('--painel-h',h+'px')}"
           "marcarTema();marcarPainel();medirPainel();requestAnimationFrame(function(){document.documentElement.classList.add('painel-pronto')});addEventListener('resize',medirPainel);addEventListener('scroll',medirPainel,{passive:true});"
           "if(window.ResizeObserver&&painelEl())new ResizeObserver(medirPainel).observe(painelEl());"
           + ARRASTE_JS + "</script>")
BOTAO_TEMA = ('<span class="controles">'
              '<button class="fonte" type="button" onclick="mudarFonte(-5)" title="Diminuir a letra" aria-label="Diminuir a letra">A−</button>'
              '<button class="fonte" type="button" onclick="mudarFonte(0)" title="Tamanho normal" aria-label="Tamanho normal da letra">A</button>'
              '<button class="fonte" type="button" onclick="mudarFonte(5)" title="Aumentar a letra" aria-label="Aumentar a letra">A+</button>'
              '<select class="tema" aria-label="Cores da página" title="Cores da página" onchange="definirTema(this.value)">'
              '<option value="claro">☀ Claro</option>'
              '<option value="sepia">◐ Sépia</option>'
              '<option value="intermediario">◑ Intermediário</option>'
              '<option value="escuro">☾ Escuro</option>'
              '</select>'
              '</span>')


CSS += leis_popup.CSS + juris_popup.CSS


def _limpo(h: str) -> str:
    return html_mod.escape(html_mod.unescape(re.sub(r"<[^>]+>", "", h)).replace("\n", " ").strip(), quote=False)


def navegacao(pagina: str, ant: tuple[str, str] | None, prox: tuple[str, str] | None) -> str:
    """No início de cada tópico (h2), links para o tópico anterior e o seguinte.

    Nas bordas, e no topo das páginas de módulo, os links levam ao módulo anterior/seguinte (ant/prox = (href, título)).
    """
    def barra(a, p):
        h = ""
        if a:
            h += f'<a class="ant" href="{a[0]}" title="{a[1]}">← {a[1]}</a>'
        if p:
            h += f'<a class="prox" href="{p[0]}" title="{p[1]}">{p[1]} →</a>'
        return f'<nav class="passo">{h}</nav>' if h else ""

    ini = pagina.find("<main>")
    corpo = pagina[ini:]
    tops = list(re.finditer(r'<h2\s+id="([^"]+)"[^>]*>(.*?)</h2>', corpo, re.S))
    alvos = [(f"#{m.group(1)}", _limpo(m.group(2))) for m in tops]
    pedacos, ult = [], 0
    if ant or prox:  # topo da página de módulo
        h1 = corpo.find("</h1>")
        if h1 >= 0:
            fim = h1 + len("</h1>")
            pedacos.append(corpo[:fim] + barra(ant and (ant[0], "Módulo anterior: " + ant[1]),
                                               prox and (prox[0], "Próximo módulo: " + prox[1])))
            ult = fim
    for i, m in enumerate(tops):
        a = alvos[i - 1] if i > 0 else (ant and (ant[0], "Módulo anterior: " + ant[1]))
        p = alvos[i + 1] if i + 1 < len(tops) else (prox and (prox[0], "Próximo módulo: " + prox[1]))
        pedacos.append(corpo[ult:m.end()] + barra(a, p))
        ult = m.end()
    pedacos.append(corpo[ult:])
    return pagina[:ini] + "".join(pedacos)


def links_qc() -> dict[str, str]:
    m = {}
    for arq in (AQUI / "questoes").glob("links-*.txt"):
        for linha in arq.read_text(encoding="utf-8").splitlines():
            if linha.strip():
                cod, uid = linha.split()
                m[cod] = QC + uid
    return m


_TOPICO = re.compile(r"^\*\*[^*].*[^*]\*\*$")
# questão transcrita: "**Q123456** (...)" ou, no caderno de Procurador Federal 2023, "**PF 2023, questão 27** (...)"
_BLOCO = re.compile(r"^\*\*(Q\d{5,8}|PF 2023, questão \d+)\*\* \(")


_SLUG = re.compile(r"questoes/provas/([\w-]+)/gabarito\.md")
_CABECALHO = re.compile(r"\A\*\*(?:Q\d{5,8}|PF 2023, questão \d+)\*\* \([^\n]*\)\n*")


def _prova_do_bloco(corpo: str) -> str:
    """Título da prova de onde a questão foi extraída (ano e banca), lido do caderno (primeira linha do prova.md)."""
    m = _SLUG.search(corpo)
    if not m:
        return ""
    try:
        titulo = (AQUI / "questoes" / "provas" / m.group(1) / "prova.md").read_text(encoding="utf-8").split("\n", 1)[0]
    except OSError:
        return ""
    return re.sub(r"^#\s*|\s*–\s*prova objetiva\s*$", "", titulo).strip()


def blocos_questoes() -> dict[str, tuple[str, str]]:
    """Código -> (prova de onde foi extraída, bloco markdown com enunciado, gabarito e comentário).
    O bloco vai entre marcas <!--lei:...--> com a lei do tópico onde foi escrito. O cabeçalho "**Qxxx** (...)" sai do corpo, porque o código já aparece no título do bloco."""
    res: dict[str, tuple[str, str]] = {}
    for f in arquivos_modulos():
        linhas = f.read_text(encoding="utf-8").split("\n")
        i, topico = 0, "cf"
        while i < len(linhas):
            m = _BLOCO.match(linhas[i])
            if not m:
                lei = leis_popup.lei_do_titulo(linhas[i])
                marca = re.fullmatch(r"<!--lei-do-tópico:(\w+)-->", linhas[i].strip())
                if lei is not None or marca:
                    topico = marca.group(1) if marca else lei
                i += 1
                continue
            j = i + 1
            while j < len(linhas) and not (_BLOCO.match(linhas[j]) or _TOPICO.match(linhas[j].strip())
                                           or linhas[j].startswith(("**Questões", "**Súmulas", "**Jurisprudência",
                                                                  "**PF 2023", "**2023, questão", "---"))):
                j += 1
            corpo = _CABECALHO.sub("", "\n".join(linhas[i + 1:j]).strip())
            # a lei do tópico de origem acompanha o bloco quando ele é repetido em outro lugar (popups de artigos)
            corpo = f"<!--lei:{topico}-->\n\n{corpo}\n\n<!--lei:fim-->"
            res.setdefault(m.group(1), (_prova_do_bloco(corpo), corpo))
            i = j
    return res


def expandir_lista(texto: str, blocos: dict[str, tuple[str, str]]) -> str:
    """Na lista final "Questões" de cada módulo, cada linha "Q... (ano) – tema" vira um bloco
    recolhível (<details>) com a questão transcrita: enunciado oficial, gabarito e comentário."""
    linhas = texto.split("\n")
    na_lista = False
    out = []
    for ln in linhas:
        if ln.startswith("**Questões"):
            na_lista = True
        elif ln.startswith("---"):
            na_lista = False
        indice = re.match(r"^Questões: (.*)$", ln)
        if indice and not na_lista:
            # índice de tópico ("Questões: Q277704, Q248558"): cada código vira um bloco recolhível
            cods = [c for c in re.findall(r"Q\d{5,8}", indice.group(1)) if c in blocos]
            if cods:
                out.append(ln)
                for c in cods:
                    # bloco sempre aberto e sem controle para recolher
                    prova, corpo = blocos[c]
                    out += ['<div class="qlista aberta">', f'<p class="qtitulo">{c}</p>',
                            f'<p class="qprova">Prova: {prova}</p>' if prova else "", "", corpo, "", "</div>"]
                continue
        m = re.match(r"^(Q\d{5,8}) \(|^(PF 2023, questão \d+) –", ln) if na_lista else None
        cod = m and (m.group(1) or m.group(2))
        if cod and cod in blocos:
            resumo = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", ln)
            prova, corpo = blocos[cod]
            out += ['<div class="qlista aberta">', f'<p class="qtitulo">{resumo}</p>',
                    f'<p class="qprova">Prova: {prova}</p>' if prova else "", "", corpo, "", "</div>"]
        else:
            out.append(ln)
    return "\n".join(out)


def main() -> None:
    SAIDA.mkdir(exist_ok=True)
    blocos = blocos_questoes()
    carimbo = datetime.now().strftime("Atualizado em %d/%m/%Y, %H:%M:%S")
    atualizado = f'<p class="atualizado">{carimbo}</p>'
    qc = links_qc()
    todas = PAGINAS + modulos()
    md_para_html = {Path(md).name: html for md, html, _ in todas}
    sem_link = set()
    lk = leis_popup.Linkador()
    jk = juris_popup.Linkador()
    for md, html, titulo in todas:
        texto = (AQUI / md).read_text(encoding="utf-8")
        disc = disciplina(html)
        if disc:
            texto = expandir_lista(texto, blocos)

        texto = jk.texto(lk.texto(texto))

        def linkar(m: re.Match) -> str:
            cod = m.group(0)
            if cod in qc:
                return f'<a class="q" href="{qc[cod]}" target="_blank" rel="noopener">{cod}</a>'
            sem_link.add(cod)
            return cod
        texto = re.sub(r"(?<![\w/])Q\d{5,8}(?!\w)", linkar, texto)
        # cadernos e gabaritos baixados (questoes/provas/<slug>/prova.md) -> provas/<slug>-prova.html
        texto = re.sub(r"\]\((?:\.\./)*(?:questoes/)?(?:provas/)?([\w-]+)/(prova|gabarito)\.md(#[^)]*)?\)",
                       lambda m: f"](provas/{m.group(1)}-{m.group(2)}.html{m.group(3) or ''})", texto)
        texto = re.sub(r"\]\((?:\.\./)?(?:[\w-]+/)*([\w-]+\.md)(#[^)]*)?\)",
                       lambda m: f"]({md_para_html.get(m.group(1), m.group(1))}{m.group(2) or ''})", texto)
        ativa = DISCIPLINAS[disc] if disc else html
        menu = "".join(f'<a href="{h}"{" class=ativo" if h == ativa else ""}>{t}</a>' for _, h, t in PAGINAS)
        antes = (f'<header class="site"><nav><a class="marca" href="index.html">AGU · Advogado da União</a>{menu}{BOTAO_TEMA}</nav></header>'
                 f'{atualizado}<div class="wrap">')
        depois = (TEMA_JS + '<script src="leis.js"></script><script src="juris.js"></script>' + leis_popup.JS + '</div><footer>Plano de estudos pessoal. Questões: enunciado do caderno oficial do Cebraspe, '
                  'gabarito definitivo e comentário próprio; o código leva à questão no Qconcursos.</footer>')
        tpl = AQUI / "_tpl.html"
        tpl.write_text("""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>$pagetitle$</title>
<style>$css$</style>""" + TEMA_HEAD + """</head><body>$include-before$
$if(toc)$<nav id="TOC">$table-of-contents$</nav>$endif$<main>$body$</main>$include-after$</body></html>""",
                       encoding="utf-8")
        (AQUI / "_antes.html").write_text(antes, encoding="utf-8")
        (AQUI / "_depois.html").write_text(depois, encoding="utf-8")
        subprocess.run(["pandoc", "-f", "gfm+raw_html", "-t", "html5", "--standalone", "--toc", "--toc-depth=3",
                        "--template", str(tpl), "-V", f"css={CSS}", "-M", f"pagetitle={titulo} – AGU",
                        "-B", str(AQUI / "_antes.html"), "-A", str(AQUI / "_depois.html"),
                        "-o", str(SAIDA / html)], input=texto.encode("utf-8"), check=True)
        for f in ("_tpl.html", "_antes.html", "_depois.html"):
            (AQUI / f).unlink()
        mods = [m for m in todas if disc and m[1].startswith(disc)]
        k = next((i for i, m in enumerate(mods) if m[1] == html), None)
        ant = (mods[k - 1][1], mods[k - 1][2]) if k else None
        prox = (mods[k + 1][1], mods[k + 1][2]) if k is not None and k + 1 < len(mods) else None
        saida = SAIDA / html
        texto_pag = navegacao(saida.read_text(encoding="utf-8"), ant, prox)
        if disc:
            texto_pag = re.sub(r"<p>(?=Módulo do <a|Convenções:)", '<p class="nota">', texto_pag, count=2)
        saida.write_text(texto_pag, encoding="utf-8")
        print("gerado:", SAIDA / html)

    (SAIDA / "leis.js").write_text(lk.js_dados(), encoding="utf-8")
    print("gerado:", SAIDA / "leis.js", f"({len(lk.usados)} artigos)")
    (SAIDA / "juris.js").write_text(jk.js_dados(), encoding="utf-8")
    print("gerado:", SAIDA / "juris.js", f"({len(jk.usados)} precedentes; sem texto: {sorted(jk.faltam)})")

    # páginas simples para cada caderno e gabarito baixado
    (SAIDA / "provas").mkdir(exist_ok=True)
    for md in sorted((AQUI / "questoes" / "provas").glob("*/*.md")):
        destino = SAIDA / "provas" / f"{md.parent.name}-{md.stem}.html"
        fonte = md.read_text(encoding="utf-8")
        if md.stem == "prova":  # número de cada questão -> questão no Qconcursos
            fonte = links_cadernos.linkar(fonte, links_cadernos.carregar(md.parent.name))
        subprocess.run(["pandoc", "-f", "gfm+raw_html", "-t", "html5", "--standalone",
                        "-M", f"pagetitle={md.parent.name} – {md.stem}",
                        "-V", f"include-before=<div class=\"barra-tema\">{BOTAO_TEMA}</div><p class=\"atualizado\">{carimbo}</p>",
                        "-V", f"include-after={TEMA_JS}",
                        "-V", f"header-includes=<style>{CSS} body{{max-width:900px;margin:auto;padding:1rem}}"
                        "table{display:table}</style>" + TEMA_HEAD,
                        "-o", str(destino)], check=True, input=fonte.encode("utf-8"))
    print("gerado:", SAIDA / "provas", "(cadernos e gabaritos)")

    cards = "".join(f'<li><a href="{h}">{t}</a></li>' for _, h, t in PAGINAS)
    (SAIDA / "index.html").write_text(f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>AGU · Advogado da União – plano de estudos</title>
<style>{CSS} main{{max-width:760px;margin:3rem auto;padding:0 1.2rem}} main li{{margin:.5rem 0;font-size:1.1rem}}</style>{TEMA_HEAD}</head>
<body><div class="barra-tema">{BOTAO_TEMA}</div>{atualizado}<main><h1>AGU · Advogado da União – plano de estudos</h1>
<p>Base: Edital nº 1 – AGU/2022 (Cebraspe), usado provisoriamente até a publicação do novo edital.</p>
<ul>{cards}</ul></main>{TEMA_JS}</body></html>""", encoding="utf-8")
    (SAIDA / ".nojekyll").write_text("", encoding="utf-8")
    print("gerado:", SAIDA / "index.html")
    if sem_link:
        print("AVISO: códigos sem link:", " ".join(sorted(sem_link)))


if __name__ == "__main__":
    main()
