"""Transforma citações de dispositivos ("art. 12, § 2º", "Lei 9.868/1999, art. 7º") em links com janela flutuante.

O texto dos artigos vem de legislacao/<lei>.json (gerado por baixar_leis.py, a partir do Planalto).
A lei de cada citação é deduzida do contexto: "do ADCT" logo depois; senão a última lei citada na mesma
oração (até o último ";" ou fim de frase); senão a lei citada no título do tópico (linha em negrito ou
cabeçalho, como "**Concessão de serviço público (Lei 8.987/1995)**"); senão a CF/1988. Citações de Constituições antigas, de Weimar
ou de Portugal não viram link.
Dispositivos de tratados são citados como "artigo 27" (nunca "art."): só viram link se o tratado estiver
nomeado logo depois ("artigo 27 da Convenção de Viena") ou antes, na mesma oração.
"""
import json
import re
from pathlib import Path

AQUI = Path(__file__).parent

# lei citada no texto -> chave do json
CHAVES = {
    "9868": "l9868", "9882": "l9882", "13300": "l13300", "12016": "l12016", "4717": "l4717", "7347": "l7347",
    "9507": "l9507", "9504": "l9504", "9096": "l9096", "9709": "l9709", "8080": "l8080", "1079": "l1079",
    "4320": "l4320", "13105": "cpc", "13655": "lindb", "4657": "lindb",
    # Direito Administrativo
    "8112": "l8112", "9784": "l9784", "14133": "l14133", "8429": "l8429", "12846": "l12846", "8987": "l8987",
    "11079": "l11079", "11107": "l11107", "13303": "l13303", "13848": "l13848", "13019": "l13019",
    "9790": "l9790", "9637": "l9637", "9636": "l9636", "9873": "l9873", "12527": "l12527", "13709": "l13709",
    "8629": "l8629", "4132": "l4132", "200": "dl200", "3365": "dl3365", "25": "dl25",
}
CHAVES_LC = {"73": "lc73", "64": "lc64"}
# siglas usadas no plano; as que não estão na base (CC, CTN, LRF) ficam sem link, em vez de cair na CF
SIGLAS = {"LIA": "l8429", "LAC": "l12846", "LPA": "l9784", "NLLC": "l14133", "LAI": "l12527", "LGPD": "l13709",
          "LACP": "l7347", "CC": None, "CTN": None, "LRF": None, "CDC": None}
SIGLA = "(?:" + "|".join(sorted(SIGLAS, key=len, reverse=True)) + r")(?![A-Za-z])"

MARCA = re.compile(
    r"\b(ADCT|CPC|LINDB|" + SIGLA + r"|CF/\d{4}|CF|Constituição(?: Federal)?(?: de (?:\d{4}|5 de outubro de 1988))?"
    r"|(?:Lei Complementar|LC)\s*(?:n[ºo.]\s*)?[\d.]+|(?:Decreto(?:-Lei)?|DL)\s*(?:n[ºo.]\s*)?[\d.]+|Lei\s*(?:n[ºo.]\s*)?[\d.]+)")
ANTIGA = re.compile(r"\b(1824|1891|1934|1937|1946|1967|1969|Weimar|Portugal|portugu[eê]s|então\s*$|Lei Fundamental"
                    r"|CF/(?!1988)\d{4})")
DEPOIS = re.compile(r"[^;()]{0,15}?\s*,?\s*d[oa]s?\s+(ADCT|CPC|LINDB|" + SIGLA + r"|CF/\d{4}|CF\b|Constituição(?: de \d{4})?"
                    r"|(?:Lei Complementar|LC)\s*(?:n[ºo.]\s*)?[\d.]+|(?:Decreto(?:-Lei)?|DL)\s*(?:n[ºo.]\s*)?[\d.]+|Lei\s*(?:n[ºo.]\s*)?[\d.]+)")
OUTRA = re.compile(r"\s*,?\s*d[oa]s?\s+(?!CF\b|Constitui)[A-Z]")
NUM = r"(\d+(?:\.\d{3})*)(?:\s*º|°)?(-[A-Z])?"
UNID = r"(?:,\s*(?:§\s*\d+\s*º?|parágrafo único|[IVXLC]+(?![\wº-])|\"[a-z]\"))"
CIT = re.compile(r"\b(art)\.\s*" + NUM + r"(" + UNID + r"*)")
# tratados: nome citado no texto -> chave do json
TRATADO = (r"Convenção de Viena(?: sobre o Direito dos Tratados)?|Convenção Americana(?: sobre Direitos Humanos)?"
           r"|Pacto de S(?:an|ão) José(?: da Costa Rica)?")
MARCA_T = re.compile(r"\b(" + TRATADO + r")")
DEPOIS_T = re.compile(r"\s*,?\s*d[oa]\s+(" + TRATADO + r")")
CIT_T = re.compile(r"\b(artigo)\s+(\d+)()()")


def chave_tratado(nome: str) -> str:
    return "viena" if "Viena" in nome else "cadh"


LISTA = re.compile(r"\b(arts)\.\s*" + NUM + r"((?:\s*(?:,|e|a|–|ou)\s*\d+(?:\.\d{3})*(?:\s*º|°)?(?:-[A-Z])?(?![\d/]))*)")


def carregar() -> dict:
    leis = {}
    for f in (AQUI / "legislacao").glob("*.json"):
        leis[f.stem] = json.loads(f.read_text(encoding="utf-8"))
    return leis


def chave_de(marca: str):
    m = marca.replace(" ", "")
    if m in ("CF", "CF/1988") or m.startswith("Constituição"):
        return None if re.search(r"\d{4}", m) and "1988" not in m else "cf"
    if m.startswith("CF/"):
        return None
    if m.startswith("Decreto") and not m.startswith("Decreto-Lei"):
        return None  # decretos regulamentares não estão na base
    if m in ("ADCT", "CPC", "LINDB"):
        return m.lower()
    if m in SIGLAS:
        return SIGLAS[m]
    num = re.sub(r"\D", "", m)
    if m.startswith(("LC", "LeiComplementar")):
        return CHAVES_LC.get(num)
    return CHAVES.get(num)


def lei_do_titulo(par: str):
    """Para um título (# ou linha toda em negrito): a lei que ele cita (ou "cf"); para outro parágrafo: None."""
    if not (par.startswith("#") or re.fullmatch(r"\*\*[^*]+\*\*", par.strip())):
        return None
    txt = re.sub(r"\[[^\]]*\]\([^)]*\)", "", par)  # títulos que são links (índice de módulos) não contam
    marcas = list(MARCA.finditer(txt))
    lei = chave_de(marcas[-1].group(1)) if marcas else None
    # tópico "ADCT" em Constitucional fala das disposições transitórias, mas os artigos soltos são da CF
    return lei if lei and lei != "adct" else "cf"


class Linkador:
    def __init__(self) -> None:
        self.leis = carregar()
        self.usados: dict[str, dict] = {}
        self.topico = "cf"  # lei do tópico corrente (artigos citados sem lei)
        self._pilha: list[str] = []

    def acompanhar(self, par: str) -> None:
        """Títulos (# ou linha toda em negrito) abrem tópico novo; se o título cita uma lei, ela vale para os
        artigos citados sem lei no tópico. Sem lei no título, vale a CF. Blocos de questões copiados para outro
        lugar da página trazem a lei do tópico de origem entre marcas <!--lei:...--> e <!--lei:fim-->.
        Um título sem a lei pode recebê-la por uma marca invisível no parágrafo seguinte: <!--lei-do-tópico:l8112-->."""
        m = re.fullmatch(r"<!--lei-do-tópico:(\w+)-->", par.strip())
        if m:  # marca invisível logo abaixo de um título que não cita a lei
            self.topico = m.group(1)
            return
        m = re.fullmatch(r"<!--lei:(\w+)-->", par.strip())
        if m:
            if m.group(1) == "fim":
                self.topico = self._pilha.pop() if self._pilha else "cf"
            else:
                self._pilha.append(self.topico)
                self.topico = m.group(1)
            return
        lei = lei_do_titulo(par)
        if lei is not None:
            self.topico = lei

    def lei_para(self, par: str, ini: int, fim: int):
        m = DEPOIS.match(par[fim:fim + 60])
        if m:
            return chave_de(m.group(1))
        if OUTRA.match(par[fim:fim + 40]):  # "art. 19 do Marco Civil": lei que não está na base
            return None
        antiga = bool(ANTIGA.search(par[max(0, ini - 120):ini]))
        antes = par[:ini]
        corte = max(antes.rfind(";"), *(x.end() for x in re.finditer(r"[.!?]\s+(?=[A-ZÁÉÍÓÚ*])", antes)), 0)
        marcas = list(MARCA.finditer(antes[corte:]))
        if marcas:
            marca = marcas[-1].group(1)
            generica = marca in ("CF", "Constituição", "Constituição Federal")
            return None if generica and antiga else chave_de(marca)
        if antiga:
            return None
        # sem lei na oração: vale a lei do título do tópico ("**Concessão de serviço público (Lei 8.987/1995)**")
        return self.topico

    def tratado_para(self, par: str, ini: int, fim: int):
        m = DEPOIS_T.match(par[fim:fim + 60])
        if m:
            return chave_tratado(m.group(1))
        antes = par[:ini]
        corte = max(antes.rfind(";"), *(x.end() for x in re.finditer(r"[.!?]\s+(?=[A-ZÁÉÍÓÚ*])", antes)), 0)
        marcas = list(MARCA_T.finditer(antes[corte:]))
        return chave_tratado(marcas[-1].group(1)) if marcas else None

    def link(self, lei: str, num: str, unid: str, rotulo: str) -> str:
        num = num.replace(".", "")
        if lei not in self.leis or num not in self.leis[lei]["arts"]:
            return rotulo
        k = f"{lei}:{num}"
        if k not in self.usados:
            self.usados[k] = {"n": self.leis[lei]["nome"], "u": self.leis[lei]["url"], "l": self.leis[lei]["arts"][num]}
        unid = unid.strip(" ,").replace('"', "")
        return (f'<a class="lei" href="{self.leis[lei]["url"]}#art{num.replace("-", "").lower()}" '
                f'data-k="{k}" data-u="{unid}">{rotulo}</a>')

    def link_intervalo(self, lei: str, ini: str, fim: str, rotulo: str) -> str:
        """Link para um intervalo de artigos: a janela mostra todos, do primeiro ao último (inclusive os "-A")."""
        ini, fim = ini.replace(".", ""), fim.replace(".", "")
        arts = self.leis.get(lei, {}).get("arts", {})
        ordem = list(arts)
        if ini not in arts or fim not in arts or ordem.index(fim) < ordem.index(ini):
            return rotulo
        faixa = ordem[ordem.index(ini):ordem.index(fim) + 1]
        if len(faixa) > 80:  # intervalo grande demais para a janela: só o primeiro artigo
            return self.link(lei, ini, "", rotulo)
        k = f"{lei}:{ini}~{fim}"
        if k not in self.usados:
            linhas = [l for n in faixa for l in arts[n]]
            self.usados[k] = {"n": f'{self.leis[lei]["nome"]}, arts. {ini} a {fim}', "u": self.leis[lei]["url"],
                              "l": linhas}
        return (f'<a class="lei" href="{self.leis[lei]["url"]}#art{ini.replace("-", "").lower()}" '
                f'data-k="{k}" data-u="">{rotulo}</a>')

    def paragrafo(self, par: str) -> str:
        if par.startswith(("#", "Marca para a prova", "<")) or "art" not in par:
            return par
        trocas = []  # (ini, fim, html)
        for m in LISTA.finditer(par):
            lei = self.lei_para(par, m.start(), m.end())
            if not lei:
                continue
            nums = []  # (ini, fim, número, separador antes dele)
            for n in re.finditer(NUM, par[m.start(2):m.end()]):
                a, b = m.start(2) + n.start(), m.start(2) + n.end()
                sep = par[nums[-1][1]:a].strip() if nums else ""
                nums.append((a, b, n.group(1) + (n.group(2) or ""), sep))
            i = 0
            while i < len(nums):
                a, b, num, _ = nums[i]
                # intervalo ("arts. 11 a 17", "arts. 19–28"): um só link com todos os artigos
                if i + 1 < len(nums) and nums[i + 1][3] in ("a", "–"):
                    b2, fim = nums[i + 1][1], nums[i + 1][2]
                    trocas.append((a, b2, self.link_intervalo(lei, num, fim, par[a:b2])))
                    i += 2
                    continue
                trocas.append((a, b, self.link(lei, num, "", par[a:b])))
                i += 1
        for m in CIT.finditer(par):
            lei = self.lei_para(par, m.start(), m.end())
            if not lei:
                continue
            ini = m.start()
            # "Lei 9.868/1999, art. 28": o link cobre também o nome da lei
            antes = re.search(r"(?:Lei Complementar|Decreto-Lei|DL|Lei|LC)\s*(?:n[ºo.]\s*)?[\d.]+(?:/\d{2,4})?,\s*$|"
                              r"\b(?:ADCT|CPC|LINDB|" + SIGLA + r"),\s*$", par[max(0, ini - 40):ini])
            if antes:
                ini -= len(antes.group(0))
            trocas.append((ini, m.end(), self.link(lei, m.group(2) + (m.group(3) or ""), m.group(4), par[ini:m.end()])))
        for m in CIT_T.finditer(par):
            lei = self.tratado_para(par, m.start(), m.end())
            if lei:
                trocas.append((m.start(), m.end(), self.link(lei, m.group(2), "", m.group(0))))
        for a, b, h in sorted(trocas, reverse=True):
            par = par[:a] + h + par[b:]
        return par

    def texto(self, md: str) -> str:
        self.topico, self._pilha = "cf", []
        saida = []
        for p in md.split("\n\n"):
            saida.append(self.paragrafo(p))
            self.acompanhar(p)
        return "\n\n".join(saida)

    def js_dados(self) -> str:
        return "window.LEIS=" + json.dumps(self.usados, ensure_ascii=False, separators=(",", ":")) + ";"


CSS = """
a.lei{color:inherit;text-decoration:underline dotted var(--ac);text-underline-offset:3px;cursor:help}
#pop-lei{position:absolute;z-index:30;display:none;width:min(580px,92vw);max-height:55vh;overflow:auto;background:var(--card);color:var(--fg);border:1px solid var(--line);border-radius:8px;box-shadow:0 10px 30px rgba(0,0,0,.28);padding:.8rem 1rem;font-size:.86rem;line-height:1.5}
#pop-lei .tit{font-weight:600;color:var(--ac);margin-bottom:.4rem}
#pop-lei p{margin:.25rem 0}
#pop-lei p.inc{padding-left:1rem}
#pop-lei p.ali{padding-left:2rem}
#pop-lei p.art{margin-top:.55rem}
#pop-lei p.art:first-of-type{margin-top:.25rem}
#pop-lei p.alvo{background:rgba(240,180,40,.22);border-radius:4px;padding-top:.1rem;padding-bottom:.1rem}
#pop-lei .rod{margin-top:.6rem;font-size:.78rem;color:var(--mut)}
"""

JS = r"""<div id="pop-lei" role="dialog"></div><script>
(function(){
var pop=document.getElementById('pop-lei'),tm=null,atual=null;
function esc(s){return s.replace(/[&<>]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;'}[c]})}
function classe(l){return /^[IVXLC]+ ?[-–]/.test(l)?'inc':(/^[a-z]\)/.test(l)?'ali':(/^Art\. ?\d/.test(l)?'art':''))}
function alvos(ls,u){if(!u)return[];var partes=u.split(/\s*,\s*/),i=0,res=[];
 partes.forEach(function(p){var re=p==='parágrafo único'?/^Parágrafo único/i:(p[0]==='§'?new RegExp('^§\\s*'+p.replace(/\D/g,'')+'\\s*º?\\b'):(/^[IVXLC]+$/.test(p)?new RegExp('^'+p+' ?[-–]'):new RegExp('^'+p+'\\)')));
  for(var j=i;j<ls.length;j++){if(re.test(ls[j])){i=j;res=[j];return}}});return res}
function jur(a){var d=(window.JURIS||{})[a.dataset.j];if(!d)return null;var h='<div class="tit">'+esc(d.t)+'</div>'+(d.s?'<div class="sub">'+esc(d.s)+'</div>':'');if(d.m)h+='<div class="resumo"><div class="rt">Em resumo</div><p><b>O que se discutia:</b> '+esc(d.m.q)+'</p><p><b>O que se decidiu:</b> '+esc(d.m.d)+'</p><p><b>Por quê:</b> '+esc(d.m.f)+'</p></div>';d.x.forEach(function(l){h+='<p>'+esc(l)+'</p>'});return h+'<div class="rod">'+esc(d.r)+' <a href="'+d.u+'" target="_blank" rel="noopener">Abrir no STF ↗</a></div>'}
function mostrar(a){if(a.classList.contains('jur')){var hj=jur(a);if(!hj)return;atual=a;pop.innerHTML=hj;pop.style.display='block';posicionar(a);pop.scrollTop=0;return}
 var d=(window.LEIS||{})[a.dataset.k];if(!d)return;atual=a;
 var al=alvos(d.l,a.dataset.u),h='<div class="tit">'+esc(d.n)+'</div>';
 d.l.forEach(function(l,i){h+='<p class="'+classe(l)+(al.indexOf(i)>=0?' alvo':'')+'">'+esc(l)+'</p>'});
 h+='<div class="rod">Texto compilado do Planalto, sem trechos revogados. <a href="'+a.href+'" target="_blank" rel="noopener">Abrir no Planalto ↗</a></div>';
 pop.innerHTML=h;pop.style.display='block';posicionar(a);
 var t=pop.querySelector('.alvo');pop.scrollTop=t?t.offsetTop-40:0}
function posicionar(a){
 var r=a.getBoundingClientRect(),w=pop.offsetWidth,x=Math.max(8,Math.min(r.left+scrollX,scrollX+document.documentElement.clientWidth-w-8));
 var y=r.bottom+scrollY+6;if(r.bottom+pop.offsetHeight>innerHeight&&r.top>pop.offsetHeight)y=r.top+scrollY-pop.offsetHeight-6;
 pop.style.left=x+'px';pop.style.top=y+'px'}
function fechar(){pop.style.display='none';atual=null}
document.addEventListener('mouseover',function(e){var a=e.target.closest&&e.target.closest('a.lei,a.jur');
 if(a){clearTimeout(tm);if(a!==atual)tm=setTimeout(function(){mostrar(a)},180)}
 else if(e.target.closest&&e.target.closest('#pop-lei')){clearTimeout(tm)}
 else if(atual){clearTimeout(tm);tm=setTimeout(fechar,300)}});
document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a.lei,a.jur');
 if(a){e.preventDefault();clearTimeout(tm);a===atual&&pop.style.display==='block'?fechar():mostrar(a)}
 else if(!(e.target.closest&&e.target.closest('#pop-lei')))fechar()});
document.addEventListener('keydown',function(e){if(e.key==='Escape')fechar()});
})();
</script>"""
