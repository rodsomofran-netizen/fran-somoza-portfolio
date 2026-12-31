#!/usr/bin/env python3
"""Builds the Spanish site from the English one, so both always share the same design and animations.

    index.html   -> es/index.html      (/es)
    m/index.html -> es/m/index.html    (/es/m/)
    immersive/index.html -> es/immersive/index.html   (/es/immersive/, trial desktop version)

Run it after EVERY change to index.html, m/index.html or immersive/index.html:   python3 tools/es/build.py
It also writes what Google reads (titles, picture texts, sitemap.xml, vercel.json) from imagenes.py: see seo.py.
It stops, and writes nothing, if an English text has no Spanish in textos.py.
"""
import ast
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
import seo
from textos import HTML, JS, PARRAFOS

HTML.setdefault(*seo.IMAGENES[seo.RETRATO])

ROOT = Path(__file__).resolve().parents[2]
CV_EN, CV_ES = "FRAN_SOMOZA_CV_27_EN.pdf", "FRAN_SOMOZA_CV_27_ES.pdf"
STR = r"""(?:'(?:[^'\\\n]|\\.)*'|"(?:[^"\\\n]|\\.)*")"""
MESES = dict(JANUARY="ENERO", FEBRUARY="FEBRERO", MARCH="MARZO", APRIL="ABRIL", MAY="MAYO", JUNE="JUNIO", JULY="JULIO",
             AUGUST="AGOSTO", SEPTEMBER="SEPTIEMBRE", OCTOBER="OCTUBRE", NOVEMBER="NOVIEMBRE", DECEMBER="DICIEMBRE")
# Texts that stay the same in Spanish.
IGUAL = {"ES", "EN", "CV", "CV.pdf", "LinkedIn", "Email", "Portfolio Fran Somoza", "FS — Fran Somoza", "Fran Somoza", "Fran Somoza Studio",
         "Nwstore / Native", "Album 1819–1823", "Software", "· Packaging", "· ADS - Newsletters", "· Motion graphics",
         "Voxel School, Madrid", "fransomoza.com", "Fran.somo.rod@gmail.com", "website", "summary_large_image", "C1-C2",
         "Meiso No Mori", "Native Skateboarding Day", "FRAN SOMOZA", "Web", "3D"}
IGUAL_RE = re.compile(r"^(· (Photoshop|Illustrator|InDesign|Premiere Pro|After Effects|Lightroom|Figma|Keynote|Office|3Ds Max|Blender"
                      r"|Comfy UI|Prestashop|Wordpress)|Wildfleur (moodboard|story|slide) \d|Zara Sunflower [A-Z]|[\d\s–—/©-]+)$")
missing, used = [], set()


def quote(text, q):
    if q == '"':
        return json.dumps(text, ensure_ascii=False)
    return "'" + text.replace("\\", "\\\\").replace("'", "\\'").replace("\n", "\\n") + "'"


def paragraph(text, where):
    if text in PARRAFOS:
        used.add(text)
        return PARRAFOS[text]
    if not text.startswith("Lorem ipsum"):
        missing.append((where, text))
    return None


def html_text(text, where):
    """Translates a text keeping the spaces around it."""
    core = text.strip()
    if core in HTML:
        used.add(core)
        return text.replace(core, HTML[core])
    if core and re.search(r"[A-Za-z]{2}", core.replace("&nbsp;", "")) and core not in IGUAL and not IGUAL_RE.match(core):
        missing.append((where, core))
    return text


def do_markup(s, where):
    def about(m):
        lines = re.findall(r'<span class="ln">(.*?)</span>', m[2])
        es = paragraph(" ".join(lines), where)
        return m[1] + "".join(f'<span class="ln">{l}</span>' for l in es) + "</p>" if es else m[0]
    s = re.sub(r'(<p(?: class="ab-note")?>)((?:<span class="ln">[^<]*</span>)+)</p>', about, s)

    def cv_intro(m):
        spans = re.findall(r'--x:([\d.]+);--y:([\d.]+);--w:([\d.]+)">([^<]*)<', m[2])
        es = paragraph(" ".join(t.strip() for *_, t in spans), where)
        if not es:
            return m[0]
        x, y0, w, _ = spans[0]
        step = (float(spans[-1][1]) - float(y0)) / (len(spans) - 1)
        return m[1] + "".join(f'\n<span class="cx cx-t para{" last" if i == len(es) - 1 else ""}" style="--x:{x};--y:{float(y0) + i * step:.3f};'
                              f'--w:{w}">{l} </span>' for i, l in enumerate(es)) + "\n</p>"
    s = re.sub(r'(<p class="cx-para">)(.*?)</p>', cv_intro, s, flags=re.S)

    # The cards written in the HTML are replaced by the script as soon as it runs: no need to translate them.
    s = re.sub(r'(<div class="rail" id="rail"[^>]*>).*?(\n      </div>\n    </div>\n    <div class="rail-footer">)', r"\1\2", s, flags=re.S)
    done = {l for v in PARRAFOS.values() for l in v}
    s = re.sub(r">([^<>]+)<", lambda m: m[0] if m[1].strip() in done else ">" + html_text(m[1], where) + "<", s)
    s = re.sub(r'\b(alt|title|aria-label|placeholder)="([^"]+)"', lambda m: f'{m[1]}="{html_text(m[2], where)}"', s)
    return re.sub(r'((?:name="description"|property="og:(?:title|description|site_name)"|name="twitter:(?:title|description)") content=")([^"]+)"',
                  lambda m: m[1] + html_text(m[2], where) + '"', s)


def do_script(s, where):
    def lines(m):
        es = paragraph(" ".join(ast.literal_eval("[" + m[2] + "]")), where)
        return m[1] + "[" + ", ".join(quote(l, m[2].strip()[0]) for l in es) + "]" if es else m[0]
    s = re.sub(rf"""((?<![\w.])['"]?(?:lines|note)['"]?\s*:\s*)\[(\s*{STR}(?:\s*,\s*{STR})*\s*)\]""", lines, s)

    def desc(m):
        es = paragraph(ast.literal_eval(m[2]), where)
        return m[1] + quote(" ".join(es), m[2][0]) if es else m[0]
    s = re.sub(rf"""((?<![\w.])['"]?description['"]?\s*:\s*)({STR})""", desc, s)
    s = re.sub(rf"""("n":"[^"]*","t":)({STR})""", desc, s)          # About me, mobile

    def cv_intro(m):                                                 # CV profile, mobile: one item per line
        items = json.loads("[" + m[0] + "]")
        es = paragraph(" ".join(i["t"] for i in items), where)
        return json.dumps({"c": "para last rv", "t": " ".join(es), "h": ""}, ensure_ascii=False) if es else m[0]
    s = re.sub(r'\{"c":"para [^{}]*\}(?:,\{"c":"para [^{}]*\})*', cv_intro, s)

    def cv_item(m):
        t = json.loads(m[2])
        if t in JS:
            used.add(t)
            t = JS[t]
        elif not (t in done_intro or t.startswith("Email ")):
            t = html_text(t, where)
        return m[1] + json.dumps(t, ensure_ascii=False)
    done_intro = {" ".join(v) for v in PARRAFOS.values()}
    s = re.sub(r'("c":\s*"[^"]*",\s*"t":\s*)("(?:[^"\\]|\\.)*")', cv_item, s)

    def literal(m):
        if m[0][1:-1] in JS:
            used.add(m[0][1:-1])
            return quote(JS[m[0][1:-1]], m[0][0])
        return m[0]
    s = re.sub(STR, literal, s)
    s = re.sub(r'(["\'])([A-Z][A-Z ]+) detail\1', r"\1\2 (detalle)\1", s)
    for m in re.finditer(rf"""(?<![\w.])['"]?(?:alt|title|tags|category|cardText)['"]?\s*:\s*(\[[^\]]*\]|{STR})""", s):
        for t in re.findall(STR, m[1]):
            t = t[1:-1]
            if re.search("[a-z]", t) and t not in JS.values() and t not in IGUAL and not IGUAL_RE.match(t) and not t.startswith(" ") and not t.endswith("(detalle)"):
                missing.append((where, t))

    # Texts inside the HTML that the scripts write
    known = "|".join(sorted(map(re.escape, HTML), key=len, reverse=True))

    def inline(m):
        used.add(m[2])
        return m[1] + HTML[m[2]] + m[3]
    s = re.sub(rf"(<(?:span|button|a|h3|b)[^<>]*>)({known})(\s*(?:<|'))", inline, s)
    s = re.sub(rf'(aria-label=")({known})(")', inline, s)
    for en, es in [("${p.title} project image", "Proyecto ${p.title}, imagen"), ("${p.title} project video", "Proyecto ${p.title}, vídeo"),
                   ("${p.title} project detail", "Proyecto ${p.title}, detalle"), ("Open ${p.title} project", "Abrir el proyecto ${p.title}"),
                   ("'Could not send. <a", "'No se pudo enviar. <a")]:
        s = s.replace(en, es)
    for en, es in MESES.items():
        s = re.sub(rf"\b{en}: (?=\d)", es + ": ", s)
    return s


def build(src, dst, mobile, trial=False):
    s = (ROOT / src).read_text(encoding="utf-8")
    s = seo.fill(s, "") if not trial else s   # filled in Spanish at the end
    en = "/immersive/?nointro" if trial else "/m/index.html?nointro" if mobile else "/?nointro"
    s, n = re.subn(r'<a href="[^"]*" hreflang="es" lang="es">ES</a> / <b aria-current="true">EN</b>',
                   f'<b aria-current="true">ES</b> / <a href="{en}" hreflang="en" lang="en">EN</a>', s)
    assert n == 1, f"{src}: ES / EN switch not found"
    parts = re.split(r"(<script\b[^>]*>.*?</script>|<style\b[^>]*>.*?</style>)", s, flags=re.S)
    s = "".join(do_script(p, src) if p.startswith("<script") else p if p.startswith("<style") else do_markup(p, src) for p in parts)
    s = s.replace('<html lang="en">', '<html lang="es">', 1).replace(CV_EN, CV_ES)
    # Addresses from the root: /es works with and without the final slash
    if trial:
        n = 1   # its addresses already start at the root, and it sends nobody to the mobile site
    elif mobile:
        s = re.sub(r"\.\./(assets|fonts|Fonts|favicon)", r"/\1", s)
        s, n = re.subn(r"location\.replace\([^;]*?'\.\./'[^;]*\);", "location.replace('/es' + location.hash);", s)
    else:
        s = re.sub(r"""(["'(=`])(?:\./)?(assets|fonts|Fonts|favicon1)(?=[/.])""", r"\1/\2", s)
        s, n = re.subn(r"location\.replace\('m/index\.html'[^;]*\);", "location.replace('/es/m/index.html' + (MOBILE_BLOCKED ? '?mobile' : '') + location.hash);", s)
    assert n == 1, f"{src}: desktop/mobile jump not found"
    return ROOT / dst, s if trial else seo.fill(s, "es", mobile)


seo.check()
out = [build("index.html", "es/index.html", False), build("m/index.html", "es/m/index.html", True)]
if (ROOT / "immersive/index.html").exists():   # the trial is not in main
    out.append(build("immersive/index.html", "es/immersive/index.html", False, True))
if missing:
    print("Falta la traducción en tools/es/textos.py de:")
    for where, t in dict.fromkeys(missing):
        print(f"  [{where}] {t}")
    sys.exit(1)
seo.write()
for path, s in out:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(s, encoding="utf-8")
    print("OK", path.relative_to(ROOT))
unused = [k for k in [*PARRAFOS, *HTML, *JS] if k not in used]
if unused:
    print("Ya no se usan:", *unused, sep="\n  ")
