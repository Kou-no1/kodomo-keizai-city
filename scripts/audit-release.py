"""RC90: static module/HTML closure and release boundary. No deployment."""
import argparse
import re
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit
ROOT=Path(__file__).resolve().parents[1]
SCREENS=('city-journey.html','city-lab.html','city-free.html','learning-stories.html','passport.html')
class Refs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag in ('script','img','source') and a.get('src'):self.refs.append(a['src'])
        if tag in ('link','a') and a.get('href'):self.refs.append(a['href'])
def audit(site):
    site=site.resolve()
    sw=(site/'sw.js').read_text(encoding='utf-8')
    core=(site/'core.mjs').read_text(encoding='utf-8')
    assert "const RELEASE='1.0.0-rc.90';" in sw
    assert "export const VERSION = '1.0.0-rc.90'" in core
    assert "export const STORAGE_KEY = 'manabitane.s09.economy-city.v1'" in core
    assert not (site/'REVIEW_ONLY.json').exists()
    cached={x for x in re.findall(r"""["']\./([^"']*)["']""",sw) if x}
    for rel in sorted(cached):
        path=site/rel
        assert path.is_file() and path.resolve().is_relative_to(site),rel
        refs=[]
        if path.suffix=='.mjs':
            refs=re.findall(r"""(?:\bfrom\s*|\bimport\s*)['"](\./[^'"]+)['"]""",path.read_text(encoding='utf-8'))
        elif rel in (*SCREENS,'learning-pack.html','learning-pack-sample.html','shop-pack.html','shop-pack-sample.html','class-pack.html','class-pack-sample.html','pack-catalog.html'):
            parser=Refs();parser.feed(path.read_text(encoding='utf-8'));refs=parser.refs
        for ref in refs:
            p=urlsplit(ref)
            if p.scheme or p.netloc or not p.path:continue
            assert not p.path.startswith('/'),(rel,ref)
            target=(path.parent/p.path).resolve()
            assert target.is_relative_to(site) and target.is_file(),(rel,ref)
            assert target.relative_to(site).as_posix() in cached,(rel,ref,'not precached')
    for rel in SCREENS:
        data=(site/rel).read_text(encoding='utf-8')
        assert data.count('data-local-read>')==1 and data.count('data-local-stop>')==1,rel
        assert 'data-local-reading-status' in data and 'aria-live="polite"' in data,rel
    print('RC90 static offline dependencies and release boundary:',len(cached),'files')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--site',type=Path,default=ROOT);a=p.parse_args();audit(a.site)
