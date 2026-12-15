"""Check the exact local site. Add --live only after public deployment."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlparse
import sys, json, zipfile, hashlib, csv, struct, re
from urllib.request import urlopen
import xml.etree.ElementTree as ET
root=Path(__file__).resolve().parents[1]
site=root/'docs'
base='https://mahdi.is-a.dev/RSAM/'
def check(ok,why):
    if not ok: raise ValueError(why)
class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags=[];self.content=[];self.ld=[];self.inside=False
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        self.tags.append((tag,a))
        if tag=='script':self.inside=a.get('type')=='application/ld+json'
    def handle_data(self,data):
        (self.ld if self.inside else self.content).append(data)
    def handle_endtag(self,tag):
        if tag=='script':self.inside=False
html=(site/'index.html').read_text(encoding='utf8')
page=Page()
page.feed(html)
check(sum(tag=='h1' for tag,a in page.tags)==1,'Expected one H1')
check([a.get('href') for t,a in page.tags if a.get('rel')=='canonical']==[base],'Canonical')
ids=[a['id'] for t,a in page.tags if 'id' in a]
check(len(ids)==len(set(ids)),'Duplicate anchors')
meta={a.get('name') or a.get('property'):a.get('content') for t,a in page.tags if t=='meta'}
for k in ('citation_title','citation_author','citation_publication_date','citation_pdf_url','og:title','og:description','og:image','twitter:card','description'):
    check(meta.get(k),k)
check('noindex' not in meta.get('robots',''),'Not indexable')
check(meta['og:url']==base and meta['citation_pdf_url']==base+'RSAM-v0.2.pdf','Origin mismatch')
for tag,a in page.tags:
    for attr in ('src','href'):
        link=a.get(attr,'')
        if not link:continue
        if link.startswith('#'):
            check(link[1:] in ids,link);continue
        if link.startswith(base):link=link[len(base):]
        if urlparse(link).scheme or not link:continue
        target=site/link.split('#')[0]
        check(target.is_file() and target.stat().st_size>0,str(target))
data=json.loads(''.join(page.ld))['@graph']
article=next(x for x in data if x['@type']=='ScholarlyArticle')
check(article['headline']==meta['citation_title'],'Title')
check(article['encoding']['contentUrl']==meta['citation_pdf_url'],'Full-text link')
check(article['image'][0]==meta['og:image'],'Preview')
visible=' '.join(' '.join(page.content).split())
check(' '.join(article['abstract'].split()) in visible,'Abstract')
check(ET.parse(site/'sitemap.xml').findtext('.//{*}loc')==base,'Sitemap')
check((site/'rsam-social.png').read_bytes()[:8]==b'\x89PNG\r\n\x1a\n','Preview PNG')
check(struct.unpack('>II',(site/'rsam-social.png').read_bytes()[16:24])==(1200,630),'Preview dimensions')
check(any(o.get('@type')=='WebApplication' and o['url']==base+'#lab' for o in data),'Lab metadata')
for js in ('rsam-core.js','rsam-worker.js','lab.js','site.js'):
    check(any(tag=='script' and a.get('src')==js and 'defer' in a for tag,a in page.tags),js)
for css in site.glob('*.css'):
    for path in re.findall(r'url\([\x22\x27]?([^\x22\x27\)]+)',css.read_text(encoding='utf8')):
        if not path.startswith('data:'):check((site/path).is_file(),path)
check((site/'RSAM-v0.2.tex').read_bytes()==(root/'paper/RSAM-v0.2.tex').read_bytes(),'Source differs')
check((site/'RSAM-v0.2.pdf').read_bytes()==(root/'paper/RSAM-v0.2.pdf').read_bytes(),'PDF differs')
check((site/'summary.csv').read_bytes()==(root/'results/summary.csv').read_bytes(),'Data differs')
with zipfile.ZipFile(site/'RSAM-v0.2-Research.zip') as archive:
    check(archive.testzip() is None,'Research package corrupted')
    check(archive.read('RSAM-v0.2/paper/RSAM-v0.2.pdf')==(site/'RSAM-v0.2.pdf').read_bytes(),'Wrong PDF in package')
with (site/'summary.csv').open(encoding='utf8') as f: rows=list(csv.DictReader(f))
check(len(rows)==18 and sum(int(x['count']) for x in rows)==18000,'Sample count')
for row in rows:
    if row['study']=='screened':
        check(row['pair_median_us'] in (site/'site.js').read_text(encoding='utf8'),'Median mismatch')
print('OK. Static links, anchors, scholarly metadata, visible abstract, sitemap, paper and results.')
if '--live' in sys.argv:
    for path in ['',*(item.relative_to(site).as_posix() for item in sorted(site.rglob('*')) if item.is_file() and item.name not in ('.nojekyll','index.html'))]:
        with urlopen(base+path,timeout=25) as resp:
            check(resp.status==200 and resp.geturl()==base+path,'Unexpected response for '+path)
            payload=resp.read()
            if path:
                check(hashlib.sha256(payload).digest()==hashlib.sha256((site/path).read_bytes()).digest(),'Public content differs for '+path)
            else:check(meta['citation_title'] in payload.decode('utf8'),'Wrong page')
            print('OK',resp.geturl())
    with urlopen(base[:-1],timeout=25) as resp:
        check(resp.geturl()==base,'Expected slash redirect')
    print('Public checks passed. Search engine inclusion is evaluated separately.')
