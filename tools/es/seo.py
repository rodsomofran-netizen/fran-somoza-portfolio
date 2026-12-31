"""What Google reads, in both languages: fills the marked places of the pages and writes sitemap.xml and the project
addresses of vercel.json. The texts are in imagenes.py. Called by build.py."""
import json
import re
import sys
from html import escape
from pathlib import Path

from imagenes import DESCRIPCION, IMAGENES, PROYECTOS, SITIO, TITULO

ROOT = Path(__file__).resolve().parents[2]
LOGO = f"{SITIO}/assets/img/1fsfs.jpg"
RETRATO = "fran-somoza-visual-designer-portrait"
PERSONA = SITIO + "/#fran-somoza"
VERIFICACION = "vurr3KUtHDTXgcUA5pQ6rjcPuteE7lcuaf9X9Jf1TU8"   # Google Search Console, fran's account: don't remove (nor the file googleb4b267a83da54bbf.html)
MOVILES = ".*(Android|iPhone|iPad|iPod|Mobile).*"
COVER = {"meiso": "assets/vid/m/meiso-hero.webp", "native": "assets/img/native-storefront-fran-somoza.webp"}   # their covers are videos


def files():
    return {p.stem: p.relative_to(ROOT).as_posix() for p in (ROOT / "assets/img").iterdir() if p.is_file()}


def project_images():
    """Pictures of each project, in the order in which index.html names them."""
    s = (ROOT / "index.html").read_text(encoding="utf-8")
    starts = [(m.start(), m[1]) for m in re.finditer(r"^\s*([a-z]+)\s*:\s*(?:std\(|\{\s*$|\{\s*title)", s, re.M)]
    out = {}
    for (a, pid), (b, _) in zip(starts, starts[1:] + [(s.index("/* language: end */"), "")]):
        out[pid] = list(dict.fromkeys(re.findall(r"assets/img/([\w-]+)\.\w+", s[a:b])))
    return {pid: ([COVER[pid]] if pid == "meiso" else []) + [files()[n] for n in out[pid]] for pid in PROYECTOS}


def check():
    have, bad = files(), []
    bad += [f"{n}: en imagenes.py pero no en assets/img" for n in IMAGENES if n not in have]
    for pid, imgs in project_images().items():
        bad += [f"{Path(i).stem} ({pid}): falta su texto en imagenes.py" for i in imgs if i.startswith("assets/img") and Path(i).stem not in IMAGENES]
    if bad:
        print("Imágenes:", *bad, sep="\n  ")
        sys.exit(1)


def head(lang, mobile):
    t, d = escape(TITULO[lang]), escape(DESCRIPCION[lang])
    url = SITIO + ("/es" if lang == "es" else "/")
    person = {"@type": "Person", "@id": PERSONA, "name": "Fran Somoza", "alternateName": ["Francisco Somoza", "Fran Somoza Studio"],
              "jobTitle": {"en": ["Visual Designer", "3D Artist"], "es": ["Diseñador visual", "Artista 3D"]}[lang], "description": DESCRIPCION[lang],
              "url": SITIO + "/", "image": f"{SITIO}/{files()[RETRATO]}", "sameAs": ["https://www.linkedin.com/in/fransomoza/"]}
    graph = [{"@type": "WebSite", "@id": SITIO + "/#website", "name": "Fran Somoza", "alternateName": ["Francisco Somoza", "fransomoza.com"],
              "url": SITIO + "/", "inLanguage": ["en", "es"], "publisher": {"@id": PERSONA}},
             {"@type": "ProfilePage", "@id": url + "#page", "url": url, "name": TITULO[lang], "inLanguage": lang,
              "isPartOf": {"@id": SITIO + "/#website"}, "mainEntity": person}]
    out = [f"<title>{t}</title>", f'<meta name="google-site-verification" content="{VERIFICACION}" />', f'<meta name="description" content="{d}">', '<meta property="og:type" content="website">',
           '<meta property="og:site_name" content="Fran Somoza">', f'<meta property="og:title" content="{t}">',
           f'<meta property="og:description" content="{d}">', f'<meta property="og:url" content="{url}">',
           f'<meta property="og:image" content="{LOGO}">', '<meta property="og:image:alt" content="FS — Fran Somoza">',
           '<meta name="twitter:card" content="summary_large_image">', f'<meta name="twitter:title" content="{t}">',
           f'<meta name="twitter:description" content="{d}">', f'<meta name="twitter:image" content="{LOGO}">',
           '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("<", "\\u003c") + "</script>"]
    return "\n".join("  " + x for x in out) + "\n"


def fill(s, lang, mobile=False):
    """lang "" empties the marked places."""
    k = 1 if lang == "es" else 0
    j = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))
    alts = {n: v[k] for n, v in IMAGENES.items()} if lang else {}
    imgs = project_images() if lang else {}
    slugs = {pid: [v[0], v[1], v[2 + k], f"{SITIO}/{COVER.get(pid) or imgs[pid][0]}", v[4]] for pid, v in PROYECTOS.items()} if lang else {}
    for pat, new in ((r"(<!-- seo: start[^\n]*-->\n).*?([ ]*<!-- seo: end -->)", head(lang, mobile) if lang else ""),
                     (r"(/\* alts \*/).*?(/\* /alts \*/)", j(alts)), (r"(/\* slugs \*/).*?(/\* /slugs \*/)", j(slugs))):
        s, n = re.subn(pat, lambda m: m[1] + new + m[2], s, flags=re.S)
        assert n == 1, pat
    if lang == "es":
        s = s.replace('alt="%s"' % IMAGENES[RETRATO][0], 'alt="%s"' % IMAGENES[RETRATO][1])
    return s


def write():
    # The English pages, keeping their own line endings
    for f, mobile in (("index.html", False), ("m/index.html", True)):
        raw = (ROOT / f).read_bytes().decode("utf-8")
        a = raw.replace("\r\n", "\n")
        nl = "\r\n" if raw.count("\r\n") > raw.count("\n") / 2 else "\n"
        b = fill(a, "en", mobile)
        if a != b:
            # only the marked places are touched, so mixed endings elsewhere stay as they are
            for pat in (r"<!-- seo: start[^\n]*-->\r?\n.*?<!-- seo: end -->", r"/\* alts \*/.*?/\* /alts \*/", r"/\* slugs \*/.*?/\* /slugs \*/"):
                new = re.search(pat, b, re.S)[0].replace("\n", nl)
                raw = re.sub(pat, lambda m: new, raw, count=1, flags=re.S)
            (ROOT / f).write_bytes(raw.encode("utf-8"))
    # sitemap.xml
    imgs, urls = project_images(), []
    pages = [("/", "/es", [files()[RETRATO]] + [COVER.get(p) or imgs[p][0] for p in PROYECTOS])]
    pages += [(f"/{v[0]}", f"/es/{v[0]}", imgs[p]) for p, v in PROYECTOS.items()]
    for en, es, pics in pages:
        alt = "".join(f'\n    <xhtml:link rel="alternate" hreflang="{l}" href="{SITIO}{u}"/>' for l, u in (("en", en), ("es", es), ("x-default", en)))
        for u in (en, es):
            urls.append(f"  <url>\n    <loc>{SITIO}{u}</loc>{alt}" + "".join(f"\n    <image:image><image:loc>{SITIO}/{i}</image:loc></image:image>" for i in dict.fromkeys(pics)) + "\n  </url>")
    (ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
                                      'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
                                      + "\n".join(urls) + "\n</urlset>\n", encoding="utf-8")
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITIO}/sitemap.xml\n", encoding="utf-8")
    # vercel.json: project addresses (rewrites) and the address Google must keep (Link headers). Everything else in the file is left alone.
    f = ROOT / "vercel.json"
    v = json.loads(f.read_text(encoding="utf-8"))
    slugs = "|".join(p[0] for p in PROYECTOS.values())
    mine = lambda r: r["source"].startswith(("/:slug(", "/es/:slug("))
    phone = [{"type": "header", "key": "user-agent", "value": MOVILES}]
    rw = [{"source": f"/es/:slug({slugs})", "has": phone, "destination": "/es/m/index.html"}, {"source": f"/es/:slug({slugs})", "destination": "/es/index.html"},
          {"source": f"/:slug({slugs})", "has": phone, "destination": "/m/index.html"}, {"source": f"/:slug({slugs})", "destination": "/index.html"}]
    v["rewrites"] = rw + [r for r in v.get("rewrites", []) if not mine(r)]
    v["headers"] = [h for h in v.get("headers", []) if not any(k["key"] == "Link" for k in h["headers"])]
    for en, es, _ in pages:
        both = "".join(f', <{SITIO}{u}>; rel="alternate"; hreflang="{l}"' for l, u in (("en", en), ("es", es), ("x-default", en)))
        for u, also in ((en, ["/index.html", "/m", "/m/", "/m/index.html"]), (es, ["/es/", "/es/index.html", "/es/m", "/es/m/", "/es/m/index.html"])):
            link = f'<{SITIO}{u}>; rel="canonical"' + both
            if en == "/":
                link += f', <{SITIO}{"/es" if u == es else ""}/m/index.html>; rel="alternate"; media="only screen and (max-width: 760px)"'
            for src in [u] + (also if en == "/" else []):
                v["headers"].append({"source": src, "headers": [{"key": "Link", "value": link}] + ([{"key": "Vary", "value": "User-Agent"}] if en != "/" else [])})
    f.write_text(json.dumps(v, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
