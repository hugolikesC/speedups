"""Reproducible note coordinates and print artwork. No web requests."""
from pathlib import Path
import base64, html, math, json, random, subprocess,tempfile,sys
here = Path(__file__).resolve().parent
regions = json.loads((here / 'regions.json').read_text())
def pos(code,i,count):
    # One point per actual Markdown page. The arrangement is a navigation index.
    name,_,color,x,y = regions[code]
    if i==0: return (x,y)
    a=math.atan2(y-510,x-800)
    rad=10+min(125,22+math.sqrt(count)*9.3)*math.sqrt(i/(count+2))
    theta=i*math.pi*(3-math.sqrt(5))+a+code*.42
    u=math.cos(theta)*rad
    v=math.sin(theta)*rad
    return round(x+u*1.02+v*.18,2), round(y+v*.67-.28*u,2)
def chart(folder,atlas,full=True):
    rng=random.Random(12429)
    points={}
    img=(here/'sky.png').read_bytes()
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="1600" height="1000" viewBox="0 0 1600 1000"><title>Speedups Galaxy</title><desc>Eight groups of linked research notes. Each colored point belongs to one note.</desc>']
    out.append("""<defs>
    <radialGradient id="glow"><stop offset="0%" stop-color="#fff" stop-opacity="0.38"/><stop offset="100%" stop-color="#aaccff" stop-opacity="0"/></radialGradient>
    <linearGradient id="shade"><stop offset="0%" stop-color="#040919" stop-opacity=".9"/><stop offset="22%" stop-color="#050819" stop-opacity=".45"/><stop offset="40%" stop-color="#000313" stop-opacity="0"/><stop offset="65%" stop-color="#000313" stop-opacity="0"/><stop offset="82%" stop-color="#030618" stop-opacity=".54"/><stop offset="100%" stop-color="#020518" stop-opacity=".93"/></linearGradient>
    <style>text{font-family:-apple-system,"Helvetica Neue",Helvetica,Arial,sans-serif;fill:#f5f7ff}.title{font-family:"Iowan Old Style","Palatino",serif;font-weight:400;font-size:63px;letter-spacing:-1.6px}.legend{font-size:17px;fill:#b3c5dc;letter-spacing:2.6px}.region{font-size:30px;font-weight:550;letter-spacing:-.35px}.cap{font-size:19px;fill:#c4cee1}.mono{font-size:16px;letter-spacing:1.8px;font-family:Menlo,monospace}</style></defs>""")
    out.append(f'<image x="0" y="0" width="1600" height="1000" xlink:href="data:image/png;base64,{base64.b64encode(img).decode()}"/>')
    out.append('<rect width="1600" height="1000" fill="url(#shade)"/>')
    for k,rx in enumerate([172,283,402,560]):
        out.append(f'<ellipse cx="800" cy="511" rx="{rx}" ry="{rx*.675}" transform="rotate(-20 800 511)" fill="none" stroke="#c2d6fc" opacity="{.22 if k%2==0 else .19}" stroke-width="1" stroke-dasharray="{"" if k%2==0 else "2 6"}"/>')
    # Each group has a single, traceable link to the central star.
    for j,(name,guide,c,x,y) in enumerate(regions):
        dx=x-800;dy=y-511
        out.append(f'<path d="M800 511 Q{800+.61*dx-.26*dy:.1f} {511+.64*dy+.19*dx:.1f} {x} {y}" stroke="{c}" fill="none" stroke-width="1.5" opacity=".59"/>')
        a=atlas[j];n=len(a);a1=[]
        for i,file in enumerate(a):
            u,v=pos(j,i,n)
            points[file]=[u,v,j]
            if i:
                best=min(a1,key=lambda t:(u-t[0])**2+(v-t[1])**2)
                if (u-best[0])**2+(v-best[1])**2<4800 and rng.random()>.12:
                    out.append(f'<path stroke="{c}" d="M{u} {v} L{best[0]} {best[1]}" stroke-width=".9" opacity=".44"/>')
                radius=1.45+1.25*rng.random()
                out.append(f'<g><title>{html.escape(Path(file).stem)}</title><circle fill="{c}" cx="{u}" cy="{v}" r="{radius*2.3:.2f}" opacity=".18"/><circle fill="{c}" cx="{u}" cy="{v}" r="{radius:.2f}"/></g>')
            a1.append((u,v))
        out.append(f'<g stroke="{c}" fill="none"><circle cx="{x}" cy="{y}" r="17" stroke-width=".8" opacity=".76"/><circle cx="{x}" cy="{y}" r="8" fill="{c}" fill-opacity=".9"/><circle cx="{x}" cy="{y}" r="4" fill="white"/></g>')
        if full:
            left=j<4
            y0=247+(j%4)*171
            mark=71 if left else 1210
            bar=340 if left else 1172
            l1=mark if left else 1207
            out.append(f'<path d="M{bar} {y0} L{bar+24*(1 if left else -1)} {y0} L{x} {y}" stroke="{c}" stroke-width="1.15" stroke-opacity=".76" fill="none"/>')
            out.append(f'<circle fill="{c}" cx="{bar}" cy="{y0}" r="3"/>')
            out.append(f'<text x="{mark}" y="{y0-27}" class="mono" style="fill:{c}">0{j+1}  /  {n:03} NOTES</text>')
            out.append(f'<text x="{mark}" y="{y0+12}" class="region">{html.escape(name)}</text>')
            out.append(f'<text x="{mark}" y="{y0+45}" class="cap">{html.escape(guide)}</text>')
    out.append('<g fill="none" stroke="#fff1db" stroke-width="1.2" opacity=".8"><circle cx="800" cy="511" r="37"/><path d="M745 511h30m50 0h30M800 456v30m0 50v30"/></g>')
    if full:
        out.append('<text x="66" y="108" class="title">Speedups Galaxy</text>')
        out.append('<text x="1532" y="75" text-anchor="end" class="legend">RESEARCH ATLAS</text>')
        out.append('<text x="1532" y="108" text-anchor="end" class="mono" style="fill:#bcb3ff">30 DEC 2026   /   03</text>')
        out.append('<path d="M70 913H1530" fill="none" stroke="#8eadd6" stroke-opacity=".42"/>')
        out.append(f'<text x="70" y="955" class="legend">8 CONSTELLATIONS    /    {len(points)} NOTES</text>')
        out.append('<text x="1530" y="955" text-anchor="end" font-size="19" style="fill:#d2d9ec">Each colored point represents one note.</text>')
    out.append('</svg>')
    return ''.join(out),points
def render(where,atlas):
    where.mkdir(parents=True,exist_ok=True)
    for full,stem in [(True,'Atlas'),(False,'Orbits')]:
        svg,points=chart(where,atlas,full)
        out=where/(stem+'.svg')
        out.write_text(svg)
        if full:(where/'coordinates.json').write_text(json.dumps(points,ensure_ascii=False,sort_keys=True,indent=1)+"\n")
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            (Path(tmp)/'user.js').write_text('user_pref("network.offline", true);\nuser_pref("app.update.auto", false);\nuser_pref("datareporting.healthreport.uploadEnabled", false);\n')
            scale=1.5
            # A separate, offline browser profile renders the static data figure.
            f=Path(tmp)/'frame.html'
            f.write_text('<html><meta charset="utf-8"><style>*{margin:0}body{background:#060b1b;overflow:hidden}svg{display:block;width:100vw;height:100vh}</style>'+svg+'</html>')
            subprocess.run(['/Applications/Firefox.app/Contents/MacOS/firefox','--no-remote','--headless','--profile',tmp,'--window-size',f'{int(1600*scale)},{int(1000*scale)}','--screenshot',str(where/(stem+'.png')),f.as_uri()],check=True,timeout=70)
            print(stem,len(points),(where/(stem+'.png')).stat().st_size)
if __name__=='__main__':
    render(here/'proofs',json.loads(Path(sys.argv[1]).read_text()))
