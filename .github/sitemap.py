"""Rebuild from the canonical HTML pages tracked in Git."""
import subprocess
from html.parser import HTMLParser
from pathlib import Path
from xml.sax.saxutils import escape

SITE = 'https://dino3dadventure.com/'
class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.images = []
        self.url = ''
        self.indexable = True

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'link' and a.get('rel') == 'canonical':
            self.url = a['href']
        if tag == 'meta' and a.get('name') == 'robots' and 'noindex' in a.get('content','').lower():
            self.indexable = False
        if tag == 'img' and a.get('src','').lstrip('/').startswith('images/') and a.get('alt'):
            self.images.append(SITE + a['src'].lstrip('/'))

def git(*args):
    return subprocess.check_output(['git', *args], text=True).strip()

lines = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">']
seen = set()
for filename in sorted(git('ls-files', '*.html').splitlines(), key=lambda x:(x!='index.html',x)):
    page = Page()
    page.feed(Path(filename).read_text(encoding='utf-8'))
    if not page.indexable or not page.url.startswith(SITE) or page.url in seen:
        continue
    seen.add(page.url)
    date = git('log','-1','--format=%cs','--',filename)
    if not date:
        raise ValueError(filename)
    lines.extend(['  <url>', f'    <loc>{escape(page.url)}</loc>', f'    <lastmod>{date}</lastmod>'])
    for img in dict.fromkeys(page.images):
        lines.append(f'    <image:image><image:loc>{escape(img)}</image:loc></image:image>')
    lines.append('  </url>')
assert SITE in seen
Path('sitemap.xml').write_text('\n'.join(lines+['</urlset>','']),encoding='utf-8')
