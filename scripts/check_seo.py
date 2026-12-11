"""Validate the static site's metadata, structured data and local links (stdlib only)."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote
import json,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]/'site_dfb'
class Page(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.meta={};self.canonical=[];self.titles=[];self.h1=0;self.ids=[];self.refs=[];self.images=[];self.base='';self.in_head=False;self.in_title=False;self.ld=False;self.buffer='';self.schemas=[]
 def handle_starttag(self,t,a):
  d=dict(a)
  if t=='head':self.in_head=True
  if t=='title' and self.in_head:self.in_title=True;self.titles.append('')
  if t=='meta':self.meta.setdefault(d.get('name',d.get('property','')),[]).append(d.get('content',''))
  if t=='base':self.base=d.get('href','')
  if t=='link' and d.get('rel')=='canonical':self.canonical.append(d.get('href',''))
  if t=='h1':self.h1+=1
  if 'id'in d:self.ids.append(d['id'])
  if t in ['a','img','script','link']:
   r=d.get('src',d.get('href',''))
   if r:self.refs.append(r)
  if t=='img':self.images.append(d)
  if t=='script' and d.get('type')=='application/ld+json':self.ld=True;self.buffer=''
 def handle_endtag(self,t):
  if t=='head':self.in_head=False
  if t=='title':self.in_title=False
  if t=='script' and self.ld:self.schemas.append(json.loads(self.buffer));self.ld=False
 def handle_data(self,d):
  if self.in_title:self.titles[-1]+=d
  if self.ld:self.buffer+=d
pages={};fail=[];warnings=[]
# 404.html is served by GitHub Pages for unknown URLs: noindex, outside the sitemap.
for f in sorted(x for x in ROOT.rglob('*.html') if x.relative_to(ROOT).as_posix()!='404.html'):
 p=Page();p.feed(f.read_text());pages[f.resolve()]=p;label=str(f.relative_to(ROOT))
 def require(ok,message):
  if not ok:fail.append(label+': '+message)
 require(len(p.titles)==1 and bool(p.titles[0].strip()),'one nonempty head title')
 require(p.h1==1,'one H1')
 require(len(p.ids)==len(set(p.ids)),'unique IDs')
 for name in ['description','robots','og:title','og:description','og:url','og:image','og:image:alt','twitter:card','twitter:title','twitter:description','twitter:image']:
  require(len(p.meta.get(name,[]))==1 and bool(p.meta[name][0]),'unique nonempty '+name)
 require(len(p.canonical)==1,'one canonical URL')
 require(bool(p.schemas),'structured data present')
 if len(p.canonical)==1:require(p.meta['og:url']==p.canonical,'og:url matches canonical')
 for img in p.images:require('alt'in img,'all images have alt attributes')
for f,p in pages.items():
 base=(f.parent/p.base).resolve() if p.base else f.parent
 for ref in p.refs:
  u=urlsplit(ref)
  if u.scheme or u.netloc:continue
  target=(ROOT/u.path.lstrip('/')).resolve() if u.path.startswith('/') else (base/unquote(u.path)).resolve() if u.path else f
  if target.is_dir():target=target/'index.html'
  if not target.exists():fail.append(str(f.relative_to(ROOT))+': missing local resource '+ref)
  elif u.fragment and target in pages and u.fragment not in pages[target].ids:warnings.append(str(f.relative_to(ROOT))+': missing anchor '+ref)
 titles=[p.titles[0] for p in pages.values()];descs=[p.meta['description'][0] for p in pages.values()]
if len(titles)!=len(set(titles)):fail.append('duplicate page titles')
if len(descs)!=len(set(descs)):fail.append('duplicate meta descriptions')
ns={'s':'http://www.sitemaps.org/schemas/sitemap/0.9'}
urls=[x.text for x in ET.parse(ROOT/'sitemap.xml').findall('.//s:loc',ns)]
if set(urls)!={p.canonical[0] for p in pages.values()}:fail.append('sitemap/canonical mismatch')
if len(urls)!=len(set(urls)):fail.append('duplicate sitemap URL')
print(f'{len(pages)} pages checked; {len(urls)} canonical sitemap URLs; {len(fail)} errors; {len(warnings)} anchor warnings.')
for x in fail:print('ERROR:',x)
for x in sorted(set(warnings)):print('WARNING:',x)
raise SystemExit(bool(fail))
