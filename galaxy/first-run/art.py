"""Draw the first-run guide as an Obsidian canvas and a static chart."""
from base64 import b64encode
from hashlib import sha256
from html import escape
import json
from math import cos, sin, pi
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent)]
from catalog import CHART, HUB, INDEX, TOOLS, GROUPS, FOLDER
from render_maps import capture

# One star per report. Coordinates are independent of the measured ratios.
POINTS = (
    ((606,270),(548,244),(607,207),(677,228),(713,281),(655,318)),
    ((540,434),(493,380),(568,357),(619,409),(599,469)),
    ((568,597),(511,548),(580,524),(638,568)),
    ((633,770),(583,718),(529,762),(566,820),(632,843),(698,815),(727,752),(694,699),(628,682),(568,662),(502,689),(455,699),(472,744)),
    ((976,265),(921,222),(994,206),(1051,246),(1031,314)),
    ((1052,433),(996,382),(934,426),(979,485),(1062,493),(1138,448),(1108,379)),
    ((1026,599),(959,572),(983,649),(1075,663)),
    ((970,775),(877,814),(1002,827)),
)
TEXT = "#f5f7ff"


def box(j):
    return (48 if j < 4 else 1184, 194+(j%4)*170, 368, 156)


def label(x,y,text,size,color=TEXT,anchor="start",weight=500,tracking=0,font="Helvetica Neue,Arial,sans-serif"):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" fill="{color}" font-size="{size}" '
            f'font-family="{font}" font-weight="{weight}" letter-spacing="{tracking}">{escape(text)}</text>')


def line(x,y,u,v,c,alpha=.45):
    return f'<path d="M{x} {y} L{u} {v}" stroke="{c}" opacity="{alpha}" fill="none"/>'


def star(x,y,c,focus=False):
    r = 7 if focus else 4.7
    parts = [f'<g transform="translate({x} {y})">',
             f'<circle r="30" fill="{c}" opacity=".18" filter="url(#shine)"/>',
             f'<path d="M-15 0H15M0 -15V15" opacity=".8" stroke="{c}"/>',
             f'<circle r="{r+5}" fill="{c}" opacity=".17"/>',
             f'<circle r="{r}" fill="{c}"/><circle r="{r*.48}" fill="white"/>']
    if focus:
        parts.append(f'<circle r="21" fill="none" stroke="{c}" stroke-width="1.5"/>'
                     f'<circle r="26" fill="none" stroke="{c}" stroke-dasharray="1 4" opacity=".84"/>')
    parts.append('</g>')
    return ''.join(parts)


def card(j):
    group = GROUPS[j]
    x,y,w,h = box(j)
    ink = group.color
    parts = [f'<g transform="translate({x} {y})">',
             f'<rect width="{w}" height="{h}" rx="18" fill="#081323" fill-opacity=".94" '
             f'stroke="{ink}" stroke-opacity=".55"/>',
             f'<rect x="22" y="23" width="43" height="26" rx="8" fill="{ink}" fill-opacity=".14"/>',
             label(44,42,f"0{j+1}",16,ink,"middle",650,1),
             label(80,42,f"{len(group.papers)} REPORTS",13,"#bfd0ea","start",600,2.5),
             label(23,83,group.label,30,ink,"start",600,-.5),
             label(24,116,group.subtitle,18,"#e3edff"),
             line(24,136,343,136,ink,.22)]
    for i in range(len(group.papers)):
        parts.append(f'<circle cx="{27+i*16}" cy="136" r="2.9" fill="{ink}"/>')
    parts.append('</g>')
    return ''.join(parts)


def chart(sky, full):
    count = sum(len(g.papers) for g in GROUPS)
    bits = ['<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            'viewBox="0 0 1600 1000" width="1600" height="1000">',
            '<title>Speedups Galaxy · The first answer</title>',
            f'<desc>Eight routes to {count} reports, from file search and launch costs to Python loops and formula readers.</desc>',
            '<defs><filter id="shine" x="-100%" y="-100%" width="300%" height="300%">'
            '<feGaussianBlur stdDeviation="13"/></filter>'
            '<linearGradient id="veil" x2="0" y2="1">'
            '<stop stop-color="#030818" stop-opacity=".85"/>'
            '<stop offset=".30" stop-color="#030818" stop-opacity=".12"/>'
            '<stop offset=".72" stop-color="#030818" stop-opacity=".08"/>'
            '<stop offset="1" stop-color="#030818" stop-opacity=".94"/></linearGradient></defs>',
            f'<image width="1600" height="1000" xlink:href="data:image/png;base64,{sky}"/>',
            '<rect width="1600" height="1000" fill="url(#veil)"/>',
            '<rect x="19" y="19" width="1562" height="962" rx="27" fill="none" stroke="#7190bc" opacity=".26"/>',
            label(800,68,"S P E E D U P S    /    G A L A X Y",15,"#afc8ec","middle",600,2),
            label(800,128,"The first answer",54,"#f9f8f3","middle",500,-1.3,"Georgia,serif"),
            label(800,166,f"Eight routes through {count} reports",20,"#c8d8ee","middle",400,.25)]
    for k,(rx,ry) in enumerate(((155,111),(287,219),(396,290))):
        bits.append(f'<ellipse cx="800" cy="511" rx="{rx}" ry="{ry}" transform="rotate(-25 800 511)" '
                    f'fill="none" stroke="#bfd4ff" stroke-width="1.1" opacity=".30" stroke-dasharray="{3+k} 6"/>')
    for i in range(72):
        t = 2*pi*i/72
        r = 93 if i%6 else 99
        bits.append(line(800+cos(t)*84,511+sin(t)*84,800+cos(t)*r,511+sin(t)*r,"#fff2d6",.58))
    bits.append('<circle cx="800" cy="511" r="79" fill="none" stroke="#ffead5" opacity=".65"/>')
    bits.append('<circle cx="800" cy="511" r="67" fill="none" stroke="#ffead5" opacity=".39"/>')
    for j,(points,group) in enumerate(zip(POINTS,GROUPS)):
        x,y,w,h = box(j)
        start = x+w if j<4 else x
        edge = y+h//2
        cx,cy = points[0]
        c = group.color
        bits.append(f'<path d="M{start} {edge} Q{(start+cx)/2} {edge-14} {cx} {cy}" '
                    f'fill="none" stroke="{c}" opacity=".76" stroke-width="1.8"/>')
        bits.append(f'<circle cx="{start}" cy="{edge}" r="4" fill="{c}"/>')
        assert len(points) == len(group.papers)
        for index, ((a,b),(p,q)) in enumerate(zip(points,points[1:])):
            bits.append(line(a,b,p,q,c,.84))
        for k,(u,v) in enumerate(points):
            bits.append(star(u,v,c,k==0))
        if full:
            bits.append(card(j))
    bits += [line(57,875,1543,875,"#adc6e5",.35), star(83,924,"#accef6",False),
             label(108,931,"One report",18,"#cbdbec"),star(325,924,"#accef6",True),
             label(366,931,"Begin a route",18,"#cbdbec"),
             label(1540,931,"FIRST RUNS    /    02.3",14,"#b9ceed","end",600,2)]
    if full:
        bits += [label(58,76,"FIELD GUIDE",14,"#b9ceed","start",600,2),
                 label(1540,76,"OBSIDIAN EDITION",14,"#b9ceed","end",600,2)]
    return ''.join(bits)+'</svg>'


def canvas():
    def ident(name):
        return sha256(("first answer "+name).encode()).hexdigest()[:16]
    nodes = [dict(id=ident("map"),type="group",x=-800,y=-500,width=1600,height=1000,
                  background="Artwork/First answer field.jpg",backgroundStyle="cover")]
    def link(k,loc,c,text):
        x,y,w,h = loc
        nodes.append(dict(id=ident(k),type="text",x=x-800,y=y-500,width=w,height=h,color=c,text=text))
    link("home",(48,45,316,86),"#a7cbe6","## [[The Galaxy.canvas|← Galaxy]]")
    link("guide",(1236,45,316,86),"#a7cbe6",f"## [[{HUB}|Reading guide]]")
    for i,group in enumerate(GROUPS):
        body = (f"0{i+1}  /  {len(group.papers)} REPORTS\n\n## [[{group.title}|{group.label}]]\n\n"
                f"{group.subtitle}")
        link(group.title,box(i),group.color,body)
    link("browse",(584,884,488,77),"#d9e8ff",f"[[{INDEX}|Measurements]]   ·   [[{TOOLS}|Choose a tool]]")
    return json.dumps(dict(nodes=nodes,edges=[]),ensure_ascii=False,indent=2)+"\n"


def render(work):
    work.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(HERE.parent/"sky.js",work/"sky.js")
    subprocess.run(["node",str(work/"sky.js")],check=True)
    sky = b64encode((work/"sky.png").read_bytes()).decode("ascii")
    capture(work,"Field",2240,1400,chart(sky,False),93)
    capture(work,"First-answer-atlas",2560,1600,chart(sky,True),91)
    (work/CHART).write_text(canvas(),encoding="utf-8")


if __name__ == "__main__":
    render(Path(sys.argv[1]).resolve())
