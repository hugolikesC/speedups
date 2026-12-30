"""Draw numbered topic maps and the full chart from the vault inventory."""
from pathlib import Path
import html
import json
import math
import random
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ART = HERE / 'plates'
sys.path.insert(0, str(ART))
from layout import points

REGIONS = json.loads((HERE/'regions.json').read_text())
INK = json.loads((ART/'palette.json').read_text())
# Centers and semi-axes of the elliptical star fields. All coordinates are in
# the 1600 by 1000 chart, also used by Canvas and by the keyboard map.
CLOUDS = ((645,239,120,77),(542,422,126,86),(522,630,101,84),(672,799,98,70),
          (937,214,131,78),(1036,403,146,93),(1089,627,105,78),(931,789,87,67))
LEGEND = ('Measure from launch', 'Choose a method', 'Keep valid results',
          'Test an idea', 'Explore proposals', 'Find an assignment',
          'Read the controls', 'Plan a new test')


def frame(parts, title, desc, height=1000):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="1600" height="{height}" viewBox="0 0 1600 {height}">'
            f'<title>{html.escape(title)}</title><desc>{html.escape(desc)}</desc>'
            + ''.join(parts) + '</svg>')


def canvas_box(j):
    return 47 if j < 4 else 1200, 170+175*(j%4), 353, 143


def arc(x,y,xx,yy,color,opacity=.5,width=1.1):
    return (f'<path d="M{x} {y} Q{(x+xx)*.5+(y-yy)*.08:.2f} '
            f'{(y+yy)*.5+(xx-x)*.11:.2f} {xx} {yy}" stroke="{color}" '
            f'stroke-width="{width}" fill="none" opacity="{opacity}"/>')


def focus(x,y,c,n=1):
    return (f'<g transform="translate({x} {y}) scale({n})" fill="none" stroke="{c}">'
            '<circle r="20" opacity=".32"/><circle r="14" stroke-dasharray="16 4 8 16" opacity=".8"/>'
            '<path d="M-24 0h9M24 0h-9M0 -24v9M0 24v-9" opacity=".8"/>'
            f'<circle r="7" fill="{c}" fill-opacity=".65"/><circle r="3.7" fill="#fff"/></g>')


def dot(x,y,c,r):
    return (f'<g transform="translate({x} {y})" fill="{c}">'
            f'<circle r="{r*3.2:.2f}" opacity=".13"/><circle r="{r:.2f}"/>'
            f'<circle r="{r*.48:.2f}" fill="#fff" opacity=".75"/></g>')


def coordinates(j, n):
    x,y,w,h = CLOUDS[j]
    return [(round(x + a*w,2),round(y + b*h,2)) for a,b in points(n, 8849 + j*817)]


def svg_body(text):
    return text.split('>',1)[1].rsplit('</svg>',1)[0]


def ornament():
    return """<defs>
    <linearGradient id="paper" x2="1" y2="0">
      <stop stop-color="#030917" stop-opacity=".98"/><stop offset=".22" stop-color="#030a19" stop-opacity=".84"/>
      <stop offset=".37" stop-color="#010615" stop-opacity=".11"/><stop offset=".50" stop-color="#010615" stop-opacity=".02"/>
      <stop offset=".67" stop-color="#010615" stop-opacity=".14"/><stop offset=".78" stop-color="#020916" stop-opacity=".86"/>
      <stop offset="1" stop-color="#020816" stop-opacity=".99"/>
    </linearGradient>
    <radialGradient id="glass"><stop offset="0" stop-color="#030919" stop-opacity=".84"/>
      <stop offset=".74" stop-color="#050c1e" stop-opacity=".5"/><stop offset="1" stop-color="#050c1e" stop-opacity="0"/>
    </radialGradient>
    <style>
      text{font-family:-apple-system,"Helvetica Neue",Helvetica,Arial,sans-serif;fill:#f3f6fc}
      .region{font-size:29px;font-weight:550;letter-spacing:-.45px}
      .cap{font-size:19px;fill:#c8d6e9}
      .mono{font-size:16px;letter-spacing:1.35px;font-family:Menlo,monospace}
      .note{fill:#bccbe1;font-size:18px}
    </style></defs>"""


def chart(atlas, sky, glyphs, full):
    coords = {}
    rng = random.Random(810045)
    out=[sky, ornament(), '<rect width="1600" height="1000" fill="url(#paper)"/>']
    for j, (rx,ry) in enumerate([(127,80),(241,171),(335,256),(462,310)]):
        out.append(f'<ellipse cx="800" cy="511" rx="{rx}" ry="{ry}" transform="rotate(-24 800 511)" '
                   f'fill="none" stroke="#cddffa" opacity=".26" stroke-dasharray="{"2 6" if j%2 else "0"}"/>')
    for j,(x,y,w,h) in enumerate(CLOUDS):
        out.append(arc(800,511,x,y,INK[j]['bright'],.54,1.3))
        out.append(f'<ellipse cx="{x}" cy="{y}" rx="{w*1.45}" ry="{h*1.5}" fill="url(#glass)"/>')
    for j, files in enumerate(atlas):
        ink = INK[j]['bright']
        cx,cy,_,_ = CLOUDS[j]
        x,y,w,h = canvas_box(j)
        xt = x+w if j<4 else x
        out.append(arc(xt,y+68,cx,cy,ink,.65,1.25))
        out.append(f'<circle cx="{xt}" cy="{y+68}" r="3.5" fill="{ink}"/>')
        pos=coordinates(j,len(files))
        previous=[]
        stars=[]
        for i,(file,(u,v)) in enumerate(zip(files,pos)):
            coords[file]=[u,v,j]
            if previous:
                a,b=min(previous,key=lambda point:(u-point[0])**2+(v-point[1])**2)
                if (u-a)**2+(v-b)**2 < 3600 and rng.random()>.14:
                    out.append(f'<path stroke="{ink}" opacity=".5" stroke-width=".95" d="M{a} {b}L{u} {v}"/>')
                size = 2.90 if '/Topics/' in file else rng.uniform(1.32,2.51)
                stars.append(dot(u,v,ink,size))
            previous.append((u,v))
        out.extend(stars)
        out.append(focus(cx,cy,ink,.8))
        if full:
            out.append(f'<g transform="translate({x+32} {y+67}) scale(.83)">{glyphs["fields"][j]}</g>')
            tx=x+70
            out.append(f'<text x="{tx}" y="{y+35}" class="mono" style="fill:{ink}">{j+1:02}   /   {len(files):03} NOTES</text>')
            out.append(f'<text x="{tx}" y="{y+78}" class="region">{html.escape(REGIONS[j][0])}</text>')
            out.append(f'<text x="{tx}" y="{y+111}" class="cap">{LEGEND[j]}</text>')
            out.append(f'<path d="M{x+8} {y+h}h318" stroke="{ink}" stroke-opacity=".24"/>')
    out.append(focus(800,511,'#fff3c3',1.56))
    if full:
        out.extend([glyphs['main'],glyphs['legend'],
                    '<path d="M62 895h1476" stroke="#7186a2" opacity=".68"/>',
                    f'<text x="64" y="947" class="mono" style="fill:#c1d2e7">8 REGIONS   /   {len(coords)} NOTES</text>',
                    '<text x="1536" y="947" text-anchor="end" class="note">Each colored point represents one note.</text>'])
    return frame(out,'Speedups Galaxy','Eight regions of linked research notes.'),coords

def topic_box(index, count):
    left=(count+1)//2
    size = left if index<left else count-left
    n = index if index<left else index-left
    x = 46 if index<left else 1104
    # Shift the two columns independently, keeping the visual center common.
    height = 127 if size >= 5 else 144
    y = round(527 + (n-(size-1)/2) * min(193, 731/size) - height/2)
    return x, y, 450, height


def detail(region, groups, glyphs, sky):
    c = INK[region]['bright']
    rng = random.Random(1255+region)
    out = [sky,ornament(),'<rect width="1600" height="1000" fill="#020910" opacity=".73"/>']
    out.append('<rect width="1600" height="1000" fill="url(#paper)"/>')
    # Subtle orbital motion in the drawing, with one marker per subgroup.
    out.append(f"""<defs>
      <radialGradient id="core" cx=".32" cy=".22" r=".85">
        <stop stop-color="{c}" stop-opacity=".55"/><stop offset=".39" stop-color="{c}" stop-opacity=".25"/>
        <stop offset="1" stop-color="#020513" stop-opacity=".97"/>
      </radialGradient>
      <radialGradient id="eclipse" cx=".41" cy=".63" r=".57">
        <stop stop-color="#010518"/><stop offset=".78" stop-color="#050c1e" stop-opacity=".76"/>
        <stop offset=".96" stop-color="#070f21" stop-opacity=".24"/><stop offset="1" stop-color="{c}"/>
      </radialGradient>
      <radialGradient id="halo">
        <stop stop-color="{c}" stop-opacity=".75"/><stop offset=".51" stop-color="{c}" stop-opacity=".27"/>
        <stop offset=".58" stop-color="{c}" stop-opacity=".15"/><stop offset="1" stop-color="{c}" stop-opacity="0"/>
      </radialGradient></defs>""")
    out.append(f'<g transform="translate(800 504)" stroke="{c}" fill="none">')
    for i in range(4):
        out.append(f'<ellipse rx="{197+i*42}" ry="{203+i*55}" transform="rotate({region*12-40})" '
                   f'stroke-opacity="{.33-.035*i}" stroke-dasharray="{"2 7" if i%2 else "0"}"/>')
    out.append('<circle r="213" fill="url(#halo)" stroke="none"/>')
    out.append(f'<circle r="126" fill="url(#core)"/><circle r="125" fill="url(#eclipse)" stroke="none"/>')
    out.append(f'<circle r="145" opacity=".5" stroke-dasharray="1.2 7.49"/>')
    for i in range(24):
        out.append(f'<path d="M0 -{148 if i%6 else 155}V-141" transform="rotate({15*i})" stroke-opacity=".73"/>')
    out.append('</g>')
    out.append('<g transform="translate(800 504) scale(1.8)">'+glyphs['fields'][region]+'</g>')
    out.append('<g transform="translate(800 65) scale(.78)">'+glyphs['fields'][region]+'</g>')
    out.append(f'<text x="800" y="129" text-anchor="middle" class="region">{html.escape(REGIONS[region][0])}</text>')
    count=len(groups)
    for i,g in enumerate(groups):
        x,y,w,h=topic_box(i,count)
        cy=y+h*.5
        left=x<800
        origin=x+w if left else x
        sy=round(cy+(504-cy)*.18)
        radius=math.sqrt(max(0,1-((sy-510)/370)**2))
        sx=round(800+(-1 if left else 1)*(190+radius*55))
        out.append(arc(origin,cy,sx,sy,c,.76,1.5))
        for dx,dy in points(len(g['members'])+1,130064+region*10+i)[1:]:
            out.append(dot(round(sx+dx*59,2),round(sy+dy*47,2),c,rng.uniform(1.8,3.2)))
        out.append(focus(sx,sy,c,.73))
        ax=sx+(23 if left else -23)
        out.append(f'<text x="{ax}" y="{sy-15}" text-anchor="{"start" if left else "end"}" '
                   f'class="mono" style="fill:#fff8de">{i+1:02}</text>')
    out.append(f'<text x="800" y="947" text-anchor="middle" class="mono" style="fill:{c}">'
               f'{region+1:02}   /   {count} TOPICS   /   {sum(len(g["members"]) for g in groups)} ENTRIES</text>')
    return frame(out,REGIONS[region][0],'One marker per subgroup with the member notes around it.')


def capture(where, filename, width, height, markup, quality):
    # A single local profile per render. Nothing from the vault is executed.
    where.mkdir(parents=True,exist_ok=True)
    svg=where/(filename+'.svg')
    svg.write_text(markup,encoding='utf-8')
    target=where/(filename+'.png')
    with TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        folder=Path(folder)
        (folder/'user.js').write_text('user_pref("network.offline", true);\nuser_pref("app.update.auto", false);\nuser_pref("datareporting.healthreport.uploadEnabled", false);\n')
        page=folder/'art.html'
        page.write_text('<!doctype html><meta charset="utf-8"><style>html,body{background:#030919;margin:0;padding:0;overflow:hidden}body>svg{display:block;width:100vw;height:100vh}</style>'+markup)
        browser='/Applications/Firefox.app/Contents/MacOS/firefox'
        subprocess.run([browser,'--no-remote','--headless','--profile',folder,
                        '--window-size',f'{width},{height}','--screenshot',target,page.as_uri()],
                       check=True,timeout=90,stderr=subprocess.PIPE)
    if quality:
        subprocess.run(['sips','-s','format','jpeg','-s','formatOptions',str(quality),target,
                       '--out',where/(filename+'.jpg')], check=True,stdout=subprocess.DEVNULL)
    print(filename,width,height,flush=True)


def render(where, atlas, topics):
    where.mkdir(parents=True,exist_ok=True)
    glyphs=json.loads(subprocess.check_output(['node', ART/'assemble.cjs']))
    sky=svg_body(subprocess.check_output(['node', ART/'spiral.cjs'],text=True))
    capture(where,'First light',1600,400,glyphs['cover'],91)
    capture(where,'Milestones',1600,130,(ART/'compass.svg').read_text(),None)
    for full,stem in [(True,'Atlas'),(False,'Orbits')]:
        svg,stars=chart(atlas,sky,glyphs,full)
        capture(where,stem,2400,1500,svg,92)
        if full:
            (where/'coordinates.json').write_text(json.dumps(stars,sort_keys=True,indent=1,ensure_ascii=False)+'\n')
    for i, (_,groups) in enumerate(topics):
        capture(where,f'Region {i+1:02}',1600,1000,detail(i,groups,glyphs,sky),88)


def canvases(atlas,topics):
    """Use native text nodes for links so the art can remain inert."""
    from hashlib import sha256
    def node(tag, **options):
        return dict(id=sha256(('atlas-'+tag).encode()).hexdigest()[:16], **options)
    def background(label):
        return node(label,type='group',x=-800,y=-500,width=1600,height=1000,
                    background='Artwork/'+label+'.jpg',backgroundStyle='cover')
    def card(tag,box,text,color):
        x,y,w,h=box
        return node(tag,type='text',x=x-800,y=y-500,width=w,height=h,text=text,color=color)
    def nav(title, label, x):
        return card(title,(x,40,332,85),'## [['+title+'|'+label+']]','#a7cbe6')
    def result(nodes):
        assert len({it['id'] for it in nodes})==len(nodes)
        return dict(nodes=nodes,edges=[])
    main=[background('Orbits'),nav('Start Here','Speedups Galaxy',47),nav('Research desk.base','Research desk',1221)]
    regions={}
    for j,(target,groups) in enumerate(topics):
        name=REGIONS[j][0]
        ink=INK[j]['bright']
        text=(f'{j+1:02}   /   {len(atlas[j])} NOTES\n\n## [[{target}|{name}]]'
              f'\n\n[[{name}|Read]]   ·   [[{target}|{len(groups)} topics →]]')
        main.append(card(name,canvas_box(j),text,ink))
        nodes=[background('Region '+f'{j+1:02}'),nav('The Galaxy.canvas','← Galaxy',46),
               nav(name,'Read this region',1221)]
        for i,g in enumerate(groups):
            title=g['title']
            text=(f"{j+1:02}.{i+1:02}  ·  {len(g['members'])} ENTRIES\n\n"
                  f"## [[{title}]]\n\n[[{g['pick']}|Open first note →]]")
            nodes.append(card(title,topic_box(i,len(groups)),text,ink))
        regions[target]=result(nodes)
    return {'The Galaxy.canvas':result(main), **regions}
