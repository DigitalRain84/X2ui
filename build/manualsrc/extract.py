"""One-off: the 4.0.4 print manual (HTML) -> manual.json, the text the Manual skin is built from (screenshots left out:
everything in the suite is drawn). Blocks: [kind, text]; kinds h3 p li li2 row. Inline: `code`, **bold** markers kept."""
import re, html, json, sys
from html.parser import HTMLParser

class P(HTMLParser):
    def __init__(s):
        super().__init__(); s.blocks = []; s.cur = None; s.kind = None; s.depth = 0; s.skip = 0; s.cells = None; s.cell = None
        s.inhead = False; s.lists = 0
    def start(s, kind):
        s.flush(); s.kind = kind; s.cur = []
    def flush(s):
        if s.cur is not None:
            t = re.sub(r'\s+', ' ', ''.join(s.cur)).strip()
            if t: s.blocks.append([s.kind, t])
        s.cur = None
    def handle_starttag(s, tag, a):
        a = dict(a)
        if tag in ('figure', 'figcaption'): s.skip += 1; return
        if tag == 'img': return
        if s.skip: return
        if tag == 'h3': s.start('h3')
        elif tag == 'p' and s.cells is None: s.start('p')
        elif tag in ('ul', 'ol'): s.flush(); s.lists += 1
        elif tag == 'li': s.start('li' if s.lists <= 1 else 'li2')
        elif tag == 'thead': s.inhead = True
        elif tag == 'tr': s.flush(); s.cells = []
        elif tag in ('td', 'th'): s.cell = []
        elif tag == 'code': s.out('`')
        elif tag in ('strong', 'b'): s.out('**')
        elif tag == 'br': s.out(' ')
    def handle_endtag(s, tag):
        if tag in ('figure', 'figcaption'): s.skip -= 1; return
        if tag == 'div' and s.skip and s._phead_open(): return
        if s.skip: return
        if tag in ('h3', 'p', 'li') and s.cells is None: s.flush()
        elif tag in ('ul', 'ol'): s.flush(); s.lists -= 1
        elif tag == 'thead': s.inhead = False
        elif tag in ('td', 'th'):
            s.cells.append(re.sub(r'\s+', ' ', ''.join(s.cell)).strip()); s.cell = None
        elif tag == 'tr':
            if not s.inhead: s.blocks.append(['row', ' | '.join(s.cells)])
            s.cells = None
        elif tag == 'code': s.out('`')
        elif tag in ('strong', 'b'): s.out('**')
    def _phead_open(s): return False
    def out(s, t):
        if s.cell is not None: s.cell.append(t)
        elif s.cur is not None: s.cur.append(t)
    def handle_data(s, d):
        if s.skip: return
        s.out(d)

src = open(sys.argv[1]).read()
body = src[src.find('<body'):]
out = []
part = None
for m in re.finditer(r'<h1[^>]*>(.*?)</h1>|(<section[^>]*id="([^"]+)"[^>]*>.*?</section>)', body, re.S):
    if m.group(1):
        t = re.sub('<[^>]+>', '', m.group(1)).strip()
        if t not in ('X2UI MANUAL', 'CONTENTS'): part = t
        continue
    sec = m.group(2)
    h2 = re.search(r'<h2>(.*?)</h2>', sec, re.S).group(1)
    t1 = re.search(r'class="t1">(.*?)<', h2).group(1)
    t2m = re.search(r'class="t2">(.*?)<', h2)
    # phead is skipped by depth counting on div: simpler to cut it out first
    sec = re.sub(r'<div class="phead">.*?</div><div class="prule"></div>', '', sec, flags=re.S)
    p = P(); p.feed(sec); p.flush()
    blocks = [[k, html.unescape(t)] for k, t in p.blocks]
    out.append({'id': m.group(3), 'part': part, 't1': html.unescape(t1), 't2': html.unescape(t2m.group(1)) if t2m else '', 'blocks': blocks})
json.dump(out, open(sys.argv[2], 'w'), indent=1, ensure_ascii=False)
print(len(out), sum(len(o['blocks']) for o in out))
