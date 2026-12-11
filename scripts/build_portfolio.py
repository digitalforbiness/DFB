"""Build the DFB portfolio and project pages from the reviewed local content."""
from pathlib import Path
from html import escape as e
import json,re,xml.etree.ElementTree as ET
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];SITE=ROOT/'site_dfb';DATA=json.loads((ROOT/'scripts/portfolio-projects.json').read_text());CONFIG=json.loads((ROOT/'scripts/seo-pages.json').read_text());ORIGIN='https://dfb.digital'
TAGS={'logo':'Logo','identite':'Identité graphique','sites-web':'Sites web','social':'Réseaux sociaux','conseil':'Conseil & marketing','applications':'Applications métier','amazon':'Amazon Mastery'}
# Preserve official shared chrome, including the corrected DFB logo and footer.
source=(SITE/'creation-sites-ecommerce-institutionnels.html').read_text();HEAD=source[:source.index('<body')];HEAD=re.sub(r'<title\b[^>]*>.*?</title>','',HEAD,flags=re.S);HEAD=re.sub(r'<script\b[^>]*type="application/ld\+json"[^>]*>.*?</script>','',HEAD,flags=re.S);HEAD=re.sub(r'<meta\b(?=[^>]*(?:name|property)="(?:description|robots|og:[^"]+|twitter:[^"]+)")[^>]*>','',HEAD);HEAD=re.sub(r'<link\b(?=[^>]*rel="canonical")[^>]*>','',HEAD);HEAD=HEAD.replace('<link rel="stylesheet" href="sites-web.css"/>','<link rel="stylesheet" href="portfolio.css"/>')
NAV=source[source.index('<!-- TopNavBar'):source.index('</header>')+9];FOOTER=re.search(r'<footer\b.*?</footer>',source,re.S)[0]
old_graph=json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',source,re.S)[1])['@graph'];COMMON=[x for x in old_graph if x['@type'] in ['Organization','WebSite']]

def image(path,alt,hero=False,cls=''):
 with Image.open(SITE/path) as im:w,h=im.size
 return f'<img src="{path}" width="{w}" height="{h}" alt="{e(alt,quote=True)}" class="{cls}" decoding="async" '+('fetchpriority="high"' if hero else 'loading="lazy"')+'/>'
def taglinks(p):return ''.join(f'<a href="portfolio.html?filtre={k}" class="pf-tag">{TAGS[k]}</a>' for k in p['tags'])
def filename(p):return 'portfolio-'+p['slug']+'.html'
def seo(path,title,description,label,img,crumbs,collection=False,project=None):
 url=ORIGIN+'/'+path
 with Image.open(SITE/img) as im:w,h=im.size
 graph=json.loads(json.dumps(COMMON));breadcrumb={'@type':'BreadcrumbList','@id':url+'#breadcrumb','itemListElement':[{'@type':'ListItem','position':i+1,'name':name,'item':ORIGIN+'/'+href} for i,(name,href) in enumerate(crumbs)]};graph.append(breadcrumb)
 page={'@type':'CollectionPage' if collection else 'WebPage','@id':url+'#webpage','url':url,'name':title,'description':description,'inLanguage':'fr-FR','isPartOf':{'@id':ORIGIN+'/#website'},'publisher':{'@id':ORIGIN+'/#organization'},'breadcrumb':{'@id':breadcrumb['@id']},'primaryImageOfPage':{'@type':'ImageObject','url':ORIGIN+'/'+img,'width':w,'height':h}}
 if collection:
  items={'@type':'ItemList','@id':url+'#projects','name':'Projets DFB','numberOfItems':len(DATA),'itemListElement':[{'@type':'ListItem','position':i+1,'name':p['name'],'url':ORIGIN+'/'+filename(p)} for i,p in enumerate(DATA)]};graph.append(items);page['mainEntity']={'@id':items['@id']}
 else:
  work={'@type':'CreativeWork','@id':url+'#project','name':project['name']+' — '+project['headline'],'description':description,'image':ORIGIN+'/'+img,'mainEntityOfPage':{'@id':page['@id']}};graph.append(work);page['mainEntity']={'@id':work['@id']}
 graph.append(page);meta=f'<title>{e(title)}</title><meta name="description" content="{e(description,quote=True)}"/><meta name="robots" content="index, follow, max-image-preview:large"/><link rel="canonical" href="{url}"/>'
 for key,value in {'og:locale':'fr_FR','og:type':'website','og:site_name':'DFB — Digital for Business','og:title':title,'og:description':description,'og:url':url,'og:image':ORIGIN+'/'+img,'og:image:type':('image/png' if img.lower().endswith('.png') else 'image/jpeg'),'og:image:width':str(w),'og:image:height':str(h),'og:image:alt':label}.items():meta+=f'<meta property="{key}" content="{e(value,quote=True)}"/>'
 for key,value in {'twitter:card':'summary_large_image','twitter:title':title,'twitter:description':description,'twitter:image':ORIGIN+'/'+img,'twitter:image:alt':label}.items():meta+=f'<meta name="{key}" content="{e(value,quote=True)}"/>'
 meta+='<script type="application/ld+json">'+json.dumps({'@context':'https://schema.org','@graph':graph},ensure_ascii=False,separators=(',',':'))+'</script>'
 CONFIG[path]={'title':title,'description':description,'label':label,'type':page['@type'],'image':img,'canonical':url}
 return HEAD.replace('</head>',meta+'</head>')
SCRIPT='''<script>
function toggleMenu(){const m=document.getElementById('mobile-menu');const open=!m.classList.toggle('hidden');document.getElementById('burger-icon').textContent=open?'close':'menu';document.getElementById('burger').setAttribute('aria-expanded',String(open));}
const b=document.getElementById('burger');if(b){b.setAttribute('aria-label','Ouvrir ou fermer le menu');b.setAttribute('aria-controls','mobile-menu');b.setAttribute('aria-expanded','false');}
const filters=[...document.querySelectorAll('[data-filter]')],cards=[...document.querySelectorAll('[data-categories]')];
function filterProjects(value){const known=filters.some(x=>x.dataset.filter===value);value=known?value:'tous';let count=0;cards.forEach(c=>{const show=value==='tous'||c.dataset.categories.split(' ').includes(value);c.hidden=!show;if(show)count++;});filters.forEach(x=>x.setAttribute('aria-pressed',String(x.dataset.filter===value)));const grid=document.querySelector('.pf-grid');if(grid)grid.dataset.filtered=String(value!=='tous');const label=document.getElementById('pf-results');if(label)label.textContent=count+' projet'+(count>1?'s':'')+(value==='tous'?' dans la sélection':' dans cette sélection');}
filters.forEach(x=>x.addEventListener('click',()=>filterProjects(x.dataset.filter)));if(filters.length)filterProjects(new URLSearchParams(location.search).get('filtre')||'tous');
</script>'''
def write(path,head,body): (SITE/path).write_text(head+'<body class="bg-deep-navy font-body-md">'+NAV+body+FOOTER+SCRIPT+'</body></html>')
def breadcrumb(items):return '<nav class="pf-crumb" aria-label="Fil d’Ariane">'+''.join(('<span aria-hidden="true">/</span>' if i else '')+(f'<a href="{href}">{e(label)}</a>' if href else '<span aria-current="page">'+e(label)+'</span>') for i,(label,href) in enumerate(items))+'</nav>'
def cta(name=None):
 ref='?reference='+__import__('urllib.parse',fromlist=['quote']).quote(name) if name else ''
 return '<section class="pf-cta"><div class="pf-wrap"><div><div class="pf-eyebrow">Votre prochain projet</div><h2>Une identité, un site,<br/>un parcours à construire ?</h2><p>Parlons de vos publics, de votre offre et de vos outils. Nous construirons un accompagnement adapté à votre projet.</p></div><div class="pf-cta-actions"><a class="pf-button" href="creation-sites-ecommerce-institutionnels.html'+ref+'#parlons-de-votre-site">Parlons de votre projet</a><a class="pf-text-link" href="creation-sites-ecommerce-institutionnels.html">Découvrir la création de sites web</a></div></div></section>'
def card(p,small=False):
 return f'<article class="pf-card" data-categories="{" ".join(p["tags"])}" style="--span:{p["span"]}"><a class="pf-card-image" href="{filename(p)}">'+image(p.get('card_image','images/portfolio/'+p['slug']+'-carte.webp'),p.get('card_alt','Projet '+p['name']+' : visuel de présentation issu du portfolio DFB.'),hero=p['slug']=='saleslydr')+f'</a><div class="pf-card-caption"><div><p class="pf-card-sector">{e(p["sector"])}</p><h2><a href="{filename(p)}">{e(p["name"])}</a></h2></div><div><p>{e(p["headline"])}</p><a class="pf-card-link" href="{filename(p)}">Découvrir le projet<span class="pf-sr"> {e(p["name"])}</span></a></div></div></article>'
# Export JPEG copies for social previews without changing the original artwork.
for p in DATA:
 if p.get('social_image'):continue
 path=SITE/'images/portfolio'/f'{p["slug"]}-carte.webp'
 with Image.open(path) as im:im.convert('RGB').save(path.with_suffix('.jpg'),quality=88,optimize=True)
filters='<button type="button" class="pf-filter" data-filter="tous" aria-pressed="true">Tous</button>'+''.join(f'<button type="button" class="pf-filter" data-filter="{k}" aria-pressed="false">{v}</button>' for k,v in TAGS.items())
body='<main class="pf-page"><header class="pf-header"><div class="pf-wrap">'+breadcrumb([('Accueil','index.html'),('Création de sites web','creation-sites-ecommerce-institutionnels.html'),('Portfolio',None)])+'<div class="pf-eyebrow">Identités · Expériences web · Applications métier</div><h1>Des marques qui prennent vie.<br/><span>Des projets qui se racontent.</span></h1><p class="pf-lead">Du premier signe graphique au site qui le prolonge, découvrez une sélection de projets DFB. E-commerce, sites institutionnels, réservation, CRM et communication : chaque réalisation relie une identité à ses usages.</p></div></header><section class="pf-selection" aria-label="Sélection des réalisations"><div class="pf-wrap"><div class="pf-filter-bar" role="group" aria-label="Filtrer les projets par expertise">'+filters+'</div><p id="pf-results" class="pf-count" role="status" aria-live="polite">16 projets dans la sélection</p><div class="pf-grid" data-filtered="false">'+''.join(card(p) for p in DATA)+'</div><noscript><p class="pf-noscript">Tous les projets sont affichés. Activez JavaScript pour utiliser les filtres par expertise.</p></noscript></div></section>'+cta()+'</main>'
body=body.replace('16 projets dans la sélection',str(len(DATA))+' projets dans la sélection')
write('portfolio.html',seo('portfolio.html','Portfolio DFB | Sites web, e-commerce et identités de marque','Découvrez les projets DFB : sites e-commerce et institutionnels, applications métier, identités visuelles et communication, avec leurs visuels et études de cas.','Portfolio DFB','images/portfolio/saleslydr-carte.jpg',[('Accueil',''),('Création de sites web','creation-sites-ecommerce-institutionnels.html'),('Portfolio','portfolio.html')],True),body)
CAPTIONS={'saleslydr':['Logo et déclinaisons de l’identité Saleslydr.','Applications de l’identité sur les supports de marque.','Présentation de Saleslydr sur mobile.'],'jules-deco':['Déclinaisons du logo Jules Déco.','Présentation de l’univers e-commerce Jules Déco.'],'obaryk':['Packaging et présentation des produits Obaryk.','Direction artistique et contenus photo de la marque.','Présentation du site Obaryk.'],'kiwi-academy':['Pages du site Kiwi Academy et parcours d’inscription.','Déclinaisons de la communication digitale Kiwi Academy.'],'neutral':['Le logo Neutral et ses déclinaisons.','Présentation du site et de la collection Neutral.','Direction artistique de la collection.','Supports éditoriaux et présentation de la collection.'],'casa-benin':['Variantes du logo Casa Bénin.','Déclinaisons de l’identité sur les supports de marque.','Pages de présentation et de réservation Casa Bénin.'],'assifep':['Marques et filiales présentées dans le projet Assifep.','Illustration de la communication et des usages numériques du groupe.'],'jrg-logistics':['Identité JRG Logistics.','Application de la marque sur les véhicules.','Pages du site JRG Logistics et présentation des services.'],'regis-de-tourris':['Déclinaisons de la marque personnelle Régis de Tourris.','Supports de communication de la marque.','Présentation des biens sur le site internet.','Contenus et présence sur les réseaux sociaux.'],'solution-chr':['Déclinaisons de l’identité Solution CHR.','Supports de communication et packaging Solution CHR.']}
for i,p in enumerate(DATA):
 slug=p['slug'];hero=p.get('hero_image','images/portfolio/'+slug+('-hero.webp' if p['source_page']>1 else '-carte.webp'));path=filename(p)
 body='<main class="pf-page pf-project">'+breadcrumb([('Accueil','index.html'),('Portfolio','portfolio.html'),(p['name'],None)])+'<figure class="pf-project-hero">'+image(hero,p.get('hero_alt','Univers du projet '+p['name']+' présenté dans le portfolio DFB.'),True)+'</figure><header class="pf-project-header"><div class="pf-wrap"><div class="pf-tags">'+taglinks(p)+'</div><h1>'+e(p['name'])+'</h1><p class="pf-project-headline">'+e(p['headline'])+'</p><p class="pf-project-intro">'+e(p['intro'])+'</p></div></header><div class="pf-wrap pf-project-layout"><aside class="pf-facts" aria-label="Repères du projet"><h2>Le projet en bref</h2><dl><dt>Univers</dt><dd>'+e(p['sector'])+'</dd><dt>Expertises</dt><dd>'+', '.join(TAGS[k] for k in p['tags'])+'</dd></dl><a class="pf-text-link" href="portfolio.html">Revenir au portfolio</a></aside><article class="pf-story" aria-label="Présentation du projet '+e(p['name'],quote=True)+'">'
 if p.get('website'):
  back='<a class="pf-text-link" href="portfolio.html">Revenir au portfolio</a>'
  visit='<a class="pf-text-link pf-live-site" href="'+e(p['website'],quote=True)+'" target="_blank" rel="noopener noreferrer">Visiter '+e(p['name'])+'</a><br/>'
  body=body.replace(back,visit+back)
 gallery=p.get('gallery',[]);galleries=[item['caption'] for item in gallery] if gallery else CAPTIONS.get(slug,[])
 for j,section in enumerate(p['sections']):
  body+='<section><h2>'+e(section['title'])+'</h2><p>'+e(section['text'])+'</p></section>'
  if j==1 and p['colors']:
   body+='<div class="pf-palette" aria-label="Palette du projet">'
   for color in p['colors']:
    rgb=[int(color[k:k+2],16) for k in (1,3,5)];light=sum(a*b for a,b in zip(rgb,[.299,.587,.114]))>165
    body+='<div style="background:'+color+';color:'+('#061A2C' if light else '#fff')+'">'+color+'</div>'
   body+='</div>'
  if j<len(galleries):
   asset=gallery[j]['image'] if gallery else 'images/portfolio/'+slug+f'-detail-{j+1}.webp';caption=galleries[j];body+='<figure class="pf-gallery"><a href="'+asset+'" target="_blank" rel="noopener" aria-label="Agrandir : '+e(caption,quote=True)+'">'+image(asset,caption)+'</a><figcaption>'+e(caption)+'</figcaption></figure>'
 # A project may have more image groups than text chapters.
 for j in range(len(p['sections']),len(galleries)):
  asset=gallery[j]['image'] if gallery else 'images/portfolio/'+slug+f'-detail-{j+1}.webp';caption=galleries[j];body+='<figure class="pf-gallery">'+image(asset,caption)+'<figcaption>'+e(caption)+'</figcaption></figure>'
 body+='</article></div>'
 nxt=DATA[(i+1)%len(DATA)];body+='<nav class="pf-next pf-wrap" aria-label="Poursuivre la découverte"><a class="pf-text-link" href="portfolio.html">Tous les projets</a><a href="'+filename(nxt)+'"><span>Projet suivant</span><strong>'+e(nxt['name'])+'</strong></a></nav>'+cta(p['name'])+'</main>'
 title=p.get('seo_title',p['name']+' : '+('projet web et identité' if 'sites-web' in p['tags'] else 'identité et communication')+' | DFB')
 desc='Découvrez le projet '+p['name']+' : '+p['headline'].rstrip('.')+' Les visuels et l’approche du projet dans le portfolio DFB.'
 write(path,seo(path,title,desc,p['name']+' — projet DFB',p.get('social_image','images/portfolio/'+slug+'-carte.jpg'),[('Accueil',''),('Portfolio','portfolio.html'),(p['name'],path)],project=p),body)
# Link the portfolio through the service page, cross-links, and shared References menus.
for file in SITE.rglob('*.html'):
 s=file.read_text()
 # Add the portfolio next to existing References menu entries, without duplicating it.
 if 'href="portfolio.html"' not in s[s.index('<header'):s.index('</header>')]:
  def menu(m):
   a=m[0]
   if 'Nos Références' not in a:return a
   return a+a.replace('href="references.html"','href="portfolio.html"').replace('Nos Références','Portfolio &amp; réalisations').replace('>cases</span>','>web</span>')
  s=re.sub(r'<a\b[^>]*href="references.html"[^>]*>.*?</a>',menu,s,flags=re.S)
 if file.name=='creation-sites-ecommerce-institutionnels.html':
  if 'id="portfolio-web"' not in s:
   featured=[next(p for p in DATA if p['slug']==slug) for slug in ['jules-deco','kiwi-academy','casa-benin']]
   section='<section id="portfolio-web" class="ws-section ws-light"><div class="ws-wrap"><div class="ws-intro"><div class="ws-label">Des projets à découvrir</div><h2>Du e-commerce au site d’école,<br/>des usages qui prennent forme.</h2><p class="ws-muted">Explorez les visuels et les démarches de nos projets : identité, site et parcours utilisateur se construisent ensemble.</p><a class="ws-btn" href="portfolio.html">Découvrir notre portfolio</a></div><div class="ws-grid">'
   for p in featured:section+='<article><a href="'+filename(p)+'">'+image(p.get('card_image','images/portfolio/'+p['slug']+'-carte.webp'),'Projet '+p['name'],cls='ws-portfolio-image')+'<h3 style="margin-top:20px">'+e(p['name'])+'</h3></a><p class="ws-muted">'+e(p['headline'])+'</p><a class="ws-link" href="'+filename(p)+'">Découvrir le projet '+e(p['name'])+'</a></article>'
   section+='</div></div></section>';s=s.replace('<section id="socle-web"',section+'<section id="socle-web"',1)
   s=s.replace('<a href="#socle-web">Le socle</a>','<a href="#portfolio-web">Réalisations</a><a href="#socle-web">Le socle</a>')
   # Personalize the brief when a reader arrives from a project; do not overwrite a user's text.
   s=s.replace("document.querySelectorAll('[data-project]')","const projectRef=new URLSearchParams(location.search).get('reference');if(projectRef){const message=document.getElementById('web-message');if(!message.value)message.value='Bonjour, le projet '+projectRef.slice(0,120)+' a retenu mon attention. Je souhaite échanger sur un projet dans cet esprit : ';}\ndocument.querySelectorAll('[data-project]')")
 if file.name=='references.html' and 'id="dfb-portfolio-discovery"' not in s:
  section='<section id="dfb-portfolio-discovery" class="bg-[#eaf3f6] text-[#061A2C] py-12 px-5 md:px-20"><div class="max-w-[1120px] mx-auto"><h2 class="font-headline-lg text-3xl mb-5">Explorez le portfolio DFB</h2><p class="mb-6">Sites web, e-commerce, identités et applications : découvrez les projets et leurs fiches détaillées.</p><a class="inline-block bg-[#061A2C] text-white px-6 py-3 font-bold" href="portfolio.html">Voir les réalisations et études de cas</a></div></section>'
  s=s.replace('</main>',section+'</main>',1)
 file.write_text(s)
(ROOT/'scripts/seo-pages.json').write_text(json.dumps(CONFIG,ensure_ascii=False,indent=2)+'\n')
ns='http://www.sitemaps.org/schemas/sitemap/0.9';ET.register_namespace('',ns);tree=ET.Element('{'+ns+'}urlset')
for c in CONFIG.values():ET.SubElement(ET.SubElement(tree,'{'+ns+'}url'),'{'+ns+'}loc').text=c['canonical']
ET.ElementTree(tree).write(SITE/'sitemap.xml',encoding='utf-8',xml_declaration=True)
print('Création : portfolio.html et',len(DATA),'fiches projets ; navigation, page offre, Références et sitemap reliés.')
