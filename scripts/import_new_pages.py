#!/usr/bin/env python3
"""Importe les nouvelles pages (portfolio, Power Platform, création de sites, blog)
dans le site React, sans toucher aux pages existantes.

Usage :  python3 scripts/import_new_pages.py <dossier site_dfb de la mise à jour>

Pour chaque page source, le script :
  * extrait le <main> (le menu et le pied de page viennent du site React) ;
  * réécrit les liens  xxx.html -> /xxx  et  images/... -> /images/... ;
  * extrait titre, description, canonical, Open Graph et JSON-LD ;
  * rassemble les CSS propres aux pages en retirant les règles globales
    (html, body, *, #main-nav, #mobile-menu) qui toucheraient le site React ;
  * copie les images utilisées dans app/public/images.

Sorties : app/src/content/new-pages/{slug}.html, pages.json, routes.json, new-pages.css
"""
import html as htmllib
import json
import os
import re
import shutil
import sys

SRC = os.path.abspath(sys.argv[1])
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, 'app', 'src', 'content', 'new-pages')
PUBLIC = os.path.join(REPO, 'app', 'public')

# Routes du site React existant : un lien vers ces pages devient /route.
REACT_ROUTES = {
    'index': '/', 'services': '/services', 'dev-applications': '/dev-applications',
    'expertise-video': '/expertise-video', 'references': '/references',
    'temoignages': '/temoignages', 'cas-etraelec': '/cas-etraelec',
    'temoignage-etraelec': '/temoignage-etraelec', 'equipe-davney': '/equipe-davney',
    'partenaires': '/partenaires', 'devenir-partenaire': '/devenir-partenaire',
    'jobs': '/jobs', 'article': '/article', 'contact': '/contact', 'cgu': '/cgu',
    'mentions-legales': '/mentions-legales', 'protection-donnees': '/protection-donnees',
}

pages = ['portfolio.html', 'power-platform.html', 'creation-sites-ecommerce-institutionnels.html',
         'blog/intelligence-artificielle-entreprise/index.html']
pages += sorted(f for f in os.listdir(SRC) if f.startswith('portfolio-') and f.endswith('.html'))


def route_for(src_rel):
    if src_rel.startswith('blog/'):
        return '/' + os.path.dirname(src_rel)
    return '/' + src_rel[:-5]


NEW_ROUTES = {route_for(p).lstrip('/'): route_for(p) for p in pages}
images = set()


def rewrite_url(url):
    if re.match(r'^(https?:|mailto:|tel:|#|data:|//)', url):
        return url
    m = re.match(r'^([^?#]*)(.*)$', url)
    path, rest = m.group(1), m.group(2)
    if path.startswith('images/') or path.startswith('/images/'):
        images.add(path.lstrip('/'))
        return '/' + path.lstrip('/') + rest
    path = path.lstrip('/')
    if path.endswith('/index.html'):
        path = path[: -len('/index.html')]
    elif path.endswith('/'):
        path = path[:-1]
    elif path.endswith('.html'):
        path = path[:-5]
    if path == 'index' and rest == '#articles':
        return '/article'
    if path in REACT_ROUTES:
        target = REACT_ROUTES[path]
    elif path in NEW_ROUTES:
        target = NEW_ROUTES[path]
    elif path == '':
        target = '/'
    else:
        sys.exit(f'Lien inconnu : {url}')
    return target + rest


def rewrite_attrs(markup):
    def sub(m):
        return f'{m.group(1)}="{rewrite_url(htmllib.unescape(m.group(2))).replace("&", "&amp;")}"'
    markup = re.sub(r'\b(href|src)="([^"]*)"', sub, markup)

    def subset(m):
        parts = []
        for item in m.group(2).split(','):
            bits = item.strip().split(' ', 1)
            bits[0] = rewrite_url(bits[0])
            parts.append(' '.join(bits))
        return f'{m.group(1)}="{", ".join(parts)}"'
    return re.sub(r'\b(srcset)="([^"]*)"', subset, markup)


# ---------------------------------------------------------------- CSS
def parse_blocks(css):
    """Retourne une liste de (prélude, corps) ; corps = texte ou liste (bloc @)."""
    out, i, n = [], 0, len(css)
    while i < n:
        j = css.find('{', i)
        if j < 0:
            break
        prelude = css[i:j].strip()
        depth, k = 1, j + 1
        while depth and k < n:
            if css[k] == '{':
                depth += 1
            elif css[k] == '}':
                depth -= 1
            k += 1
        body = css[j + 1:k - 1]
        if prelude.startswith('@media') or prelude.startswith('@supports'):
            out.append((prelude, parse_blocks(body)))
        else:
            out.append((prelude, body))
        i = k
    return out


GLOBAL = re.compile(r'^(html|body|\*|:root\s*\*|#main-nav|#mobile-menu|#burger)\b|^\*$')


def clean_blocks(blocks, scope_readability=False):
    out = []
    for prelude, body in blocks:
        if isinstance(body, list):
            inner = clean_blocks(body, scope_readability)
            if inner:
                out.append(f'{prelude}{{{inner}}}')
            continue
        sels = [s.strip() for s in prelude.split(',')]
        keep = []
        for s in sels:
            if GLOBAL.match(s):
                continue
            if s.startswith('main:not('):
                s = '.dfb-np > div' + s[len('main'):]
            keep.append(s)
        if keep:
            out.append(f'{",".join(keep)}{{{body.strip()}}}')
    return '\n'.join(out)


css_chunks = {}


def add_css(name, css):
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    cleaned = clean_blocks(parse_blocks(css))
    cleaned = re.sub(r'url\((["\']?)(?!data:|https?:)([^)"\']+)\1\)',
                     lambda m: f'url({m.group(1)}{rewrite_url(m.group(2))}{m.group(1)})', cleaned)
    if cleaned and cleaned not in css_chunks.values():
        css_chunks[name] = cleaned


# ---------------------------------------------------------------- pages
os.makedirs(OUT, exist_ok=True)
meta = {}
for rel in pages:
    src = open(os.path.join(SRC, rel), encoding='utf-8').read()
    slug = route_for(rel).strip('/').replace('/', '--')
    main = re.search(r'<main\b.*?</main>', src, re.S).group(0)
    main = re.sub(r'<!-- DFB:[^>]*-->', '', main)
    main = rewrite_attrs(main)
    # Le site React fournit déjà <main> : le contenu devient un <div>.
    main = re.sub(r'^<main\b', '<div', main)
    main = re.sub(r'</main>$', '</div>', main)
    open(os.path.join(OUT, slug + '.html'), 'w', encoding='utf-8').write(main + '\n')

    head = src.split('<body', 1)[0]
    for href in re.findall(r'<link rel="stylesheet" href="([^"]+\.css)"', head):
        if 'assets/dfb.css' in href:
            continue
        add_css(href, open(os.path.join(SRC, href), encoding='utf-8').read())
    for i, block in enumerate(re.findall(r'<style[^>]*>(.*?)</style>', src, re.S)):
        if 'bento-grid' in block and len(block) < 600:
            continue  # styles communs déjà présents dans le site React
        add_css(f'{rel}#{i}', block)

    def m1(pat):
        m = re.search(pat, head, re.S)
        return htmllib.unescape(m.group(1)) if m else ''
    canonical = 'https://dfb.digital' + route_for(rel)
    meta[slug] = {
        'path': route_for(rel),
        'title': m1(r'<title>(.*?)</title>'),
        'description': m1(r'<meta name="description" content="([^"]*)"'),
        'canonical': canonical,
        'ogImage': m1(r'<meta property="og:image" content="([^"]*)"'),
        'ogType': m1(r'<meta property="og:type" content="([^"]*)"') or 'website',
        # URLs .html du JSON-LD -> routes propres du site React
        'jsonld': [re.sub(r'https://dfb\.digital/([\w/-]+?)(?:/index)?\.html', r'https://dfb.digital/\1', j.strip())
                   for j in re.findall(r'<script type="application/ld\+json">(.*?)</script>', src, re.S)],
    }

json.dump(meta, open(os.path.join(OUT, 'pages.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
# Liste légère des routes (chargée avec l'application ; le reste à la demande).
json.dump({k: v['path'] for k, v in meta.items()}, open(os.path.join(OUT, 'routes.json'), 'w', encoding='utf-8'), indent=1)
open(os.path.join(OUT, 'new-pages.css'), 'w', encoding='utf-8').write(
    '/* Styles des nouvelles pages (générés par scripts/import_new_pages.py). */\n'
    + '\n'.join(css_chunks.values()) + '\n')

# Images : on ne remplace jamais une image déjà présente dans le site React.
copied = 0
for img in sorted(images):
    src_img = os.path.join(SRC, img)
    dst = os.path.join(PUBLIC, img)
    if not os.path.exists(src_img):
        sys.exit(f'Image manquante : {img}')
    if not os.path.exists(dst):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src_img, dst)
        copied += 1
print(f'{len(pages)} pages, {len(css_chunks)} feuilles de style, {len(images)} images ({copied} copiées)')
