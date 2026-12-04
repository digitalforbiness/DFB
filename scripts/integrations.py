"""Inject DFB's shared integrations into every page of the static site (stdlib only).

Adds, between DFB markers so the script can be re-run safely:
  * Google Tag Manager (GTM-MXRXD374): <script> in <head> + <noscript> right after <body>;
  * assets/dfb.css in <head> and assets/dfb.js before </body>
    (Web3Forms + hCaptcha forms, cookie-consent banner).

Usage:
  python3 scripts/integrations.py          # write the integrations into every page
  python3 scripts/integrations.py --check  # CI: fail if a page is missing or has stale integrations

Run it again after scripts/build_portfolio.py, which rebuilds the portfolio pages.
"""
from pathlib import Path
import os, re, sys

SITE = Path(__file__).resolve().parents[1] / 'site_dfb'
GTM_ID = 'GTM-MXRXD374'

GTM_HEAD = (
    "<!-- DFB:gtm -->\n"
    "<!-- Google Tag Manager -->\n"
    "<script>(function(w,d,s,l,i){w[l]=w[l]||[];w[l].push({'gtm.start':\n"
    "new Date().getTime(),event:'gtm.js'});var f=d.getElementsByTagName(s)[0],\n"
    "j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src=\n"
    "'https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);\n"
    f"}})(window,document,'script','dataLayer','{GTM_ID}');</script>\n"
    "<!-- End Google Tag Manager -->\n"
    "<!-- /DFB:gtm -->"
)
GTM_BODY = (
    "<!-- DFB:gtm-noscript -->\n"
    "<!-- Google Tag Manager (noscript) -->\n"
    f'<noscript><iframe src="https://www.googletagmanager.com/ns.html?id={GTM_ID}" '
    'height="0" width="0" style="display:none;visibility:hidden"></iframe></noscript>\n'
    "<!-- End Google Tag Manager (noscript) -->\n"
    "<!-- /DFB:gtm-noscript -->"
)


def css_block(root):
    return f'<!-- DFB:css --><link rel="stylesheet" href="{root}assets/dfb.css"/><!-- /DFB:css -->'


def js_block(root):
    return f'<!-- DFB:js --><script src="{root}assets/dfb.js" defer></script><!-- /DFB:js -->'


def root_prefix(page, html):
    # Pages with <base href> already resolve relative URLs from the site root.
    if re.search(r'<base\b[^>]*href=', html[:html.find('</head>')], re.I):
        return ''
    rel = os.path.relpath(SITE, page.parent)
    return '' if rel == '.' else rel.replace(os.sep, '/') + '/'


def strip(html, name):
    # Every block is inserted as '\n' + block, so removing exactly that is lossless.
    return re.sub(rf'\n<!-- DFB:{name} -->.*?<!-- /DFB:{name} -->', '', html, flags=re.S)


def inject(page):
    original = page.read_text(encoding='utf-8')
    html = original
    for name in ('gtm', 'gtm-noscript', 'css', 'js'):
        html = strip(html, name)
    root = root_prefix(page, html)

    # GTM as high in <head> as possible, right after the charset declaration.
    charset = re.search(r'<meta\s+charset=[^>]*>', html, re.I)
    head = charset or re.search(r'<head\b[^>]*>', html, re.I)
    if not head:
        raise SystemExit(f'{page}: no <head> found')
    html = html[:head.end()] + '\n' + GTM_HEAD + html[head.end():]

    end_head = html.lower().index('</head>')
    html = html[:end_head] + '\n' + css_block(root) + html[end_head:]

    body = re.search(r'<body\b[^>]*>', html, re.I)
    if not body:
        raise SystemExit(f'{page}: no <body> found')
    html = html[:body.end()] + '\n' + GTM_BODY + html[body.end():]

    end_body = html.lower().rindex('</body>')
    html = html[:end_body] + '\n' + js_block(root) + html[end_body:]
    return original, html


def main():
    check = '--check' in sys.argv
    pages = sorted(SITE.rglob('*.html'))
    stale = []
    for page in pages:
        original, html = inject(page)
        if original != html:
            stale.append(page.relative_to(SITE))
            if not check:
                page.write_text(html, encoding='utf-8')
    if check:
        for p in stale:
            print('MISSING/STALE integrations:', p)
        print(f'{len(pages)} pages checked; {len(stale)} need scripts/integrations.py.')
        raise SystemExit(bool(stale))
    print(f'{len(pages)} pages processed; {len(stale)} updated.')


if __name__ == '__main__':
    main()
