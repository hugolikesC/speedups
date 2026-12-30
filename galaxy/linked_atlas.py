"""Create a script-free navigation chart from the generated note index."""
import html
import json
import math
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from render_maps import canvas_box
from urllib.parse import parse_qs, quote, urlparse
from xml.etree import ElementTree as ET

def encode(path):
    return "obsidian://open?vault=Speedups%20Galaxy&amp;file=" + quote(path, safe="")

def zone(x, y, others):
    # Clip a small polygon to its nearest-neighbor cell. A point can never
    # intercept a click meant for the point next to it.
    pg = [(x + 12 * math.cos(t*math.pi/8), y + 12 * math.sin(t*math.pi/8)) for t in range(16)]
    for u,v,_ in others:
        dx,dy = u-x,v-y
        if dx*dx+dy*dy>24*24 or (x==u and y==v):
            continue
        def dist(p):
            return (p[0]-(x+u)*.5)*dx+(p[1]-(y+v)*.5)*dy
        new = []
        for a,b in zip(pg,pg[1:]+pg[:1]):
            aa,bb = dist(a),dist(b)
            if aa<=0:
                new.append(a)
            if (aa>0)!=(bb>0):
                t=aa/(aa-bb)
                new.append((a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t))
        pg=new
    assert len(pg)>2
    return ' '.join(f'{u:.3f},{v:.3f}' for u,v in pg)

def build(vault, output):
    assert vault.name == 'Speedups Galaxy'
    proof = vault.with_name(vault.name+' proof')
    stars = json.loads((proof/'coordinates.json').read_text())
    groups = json.loads(vault.with_name(vault.name+'.index.json').read_text())
    assert len(stars)==sum(map(len,groups))==len({(x,y) for x,y,_ in stars.values()})
    assert set(stars)=={p.relative_to(vault).as_posix() for p in vault.rglob('*.md')}
    svg=(proof/'Atlas.svg').read_text().rsplit('</svg>',1)[0]
    svg=svg.replace('width="1600" height="1000" viewBox', 'width="100%" height="100%" viewBox',1)
    svg=svg.replace('Each colored point represents one note.', 'Select a star or topic to open its note in Obsidian.')
    svg=svg.replace('aria-label="RESEARCH ATLAS / IV"','aria-label="Research desk"')
    parts=[svg,'<style>a{cursor:pointer}.hit{fill:transparent;stroke:transparent;stroke-width:1.5}.tip{display:none;pointer-events:none}a:hover .hit,a:focus .hit{fill:#fff;fill-opacity:.32;stroke:#fff}a:hover .tip,a:focus-visible .tip{display:inline}.tip text{font-size:21px;text-anchor:middle;fill:white}</style>']
    def add(path,shape,tip=True):
        assert (vault/path).is_file()
        name=html.escape(Path(path).stem,quote=True)
        parts.append(f'<a xlink:href="{encode(path)}" aria-label="{name}"><title>{name}</title>{shape}')
        if tip:
            parts.append(f'<g class="tip"><rect x="54" y="917" width="1492" height="65" rx="8" fill="#0b1024"/><text x="800" y="957">{name}</text></g>')
        parts.append('</a>')
    add('Start Here.md','<rect class="hit" x="46" y="20" width="705" height="102" rx="13"/>')
    add('Research desk.base','<rect class="hit" x="1114" y="35" width="448" height="88" rx="13"/>')
    add('The Galaxy.canvas','<circle class="hit" cx="800" cy="511" r="38"/>')
    for j,group in enumerate(groups):
        x,y,w,h=canvas_box(j)
        add(group[0],f'<rect class="hit" x="{x}" y="{y}" width="{w}" height="{h}" rx="11"/>')
    coords=list(stars.values())
    for group in groups:
        for f in group:
            x,y,_=stars[f]
            add(f,'<polygon class="hit" points="'+zone(x,y,coords)+'"/>')
    parts.append('</svg>')
    full=''.join(parts)
    r=ET.fromstring(full)
    suffix='{http://www.w3.org/1999/xlink}href'
    links=[a.get(suffix) for a in r.iter('{http://www.w3.org/2000/svg}a')]
    assert len(links)==len(stars)+len(groups)+3
    assert '<script' not in full and not any(k in full for k in ('onload=','onerror=','onclick=','javascript:'))
    actual=set()
    for uri in links:
        parsed=urlparse(uri)
        assert (parsed.scheme,parsed.netloc)==('obsidian','open')
        params=parse_qs(parsed.query,strict_parsing=True)
        assert set(params)=={'vault','file'} and params['vault']==[vault.name]
        filepath,=params['file']
        assert (vault/filepath).is_file()
        actual.add(filepath)
    assert actual==set(stars)|{'The Galaxy.canvas','Research desk.base'}
    output.write_text(full+'\n',encoding='utf-8')
    print(len(links),'links verified for',len(actual),'distinct files')

if __name__=='__main__':
    build(Path(sys.argv[1]),Path(sys.argv[2]))
