"""Create a linked field guide from the pinned public tree and published base archive."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import posixpath
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.parse import quote, unquote
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(HERE))
from catalog import CHART, HUB, INDEX, TOOLS, GROUPS, FOLDER
from art import canvas, render
from navigation import interactive

OLD = "85dda17b886960de6e816f0f2a438b8874b79295"
BASE = "de21fa0c471065ace23caf9f585e0caee73ded39d3370fc7400f6b7e43979ce1"
PREFIX = "benchmarks/accelerator/"
SITE = "https://github.com/hugolikesC/speedups"
VAULT = "Speedups Galaxy"
MIX = PREFIX+"ordinary-loops/single-count/corrected/"
MIX_PAGE = MIX+"MIX.md"
CHART_FILE = "First-answer-mix.html"
DOWNLOAD = SITE+"/releases/download/galaxy-v2.3.0/"+CHART_FILE
MANUAL = {
    "first-run":"Pick the first-run command",
    "first-install":"Install the Python tools",
    "sums":"Total rows across tables",
    "range-sums":"Total nested ranges",
    "periodic":"Repeat arithmetic assignments",
    "walk":"Follow a weighted route",
    "conditional":"Test a rate or count events",
    "rounded":"Calculate a whole-unit charge",
    "tiered":"Change a rate by time and volume",
    "paired":"Compare two rounded schedules",
    "grid":"Count choices inside a grid",
    "formula":"Read an integer formula in Python",
    "loops":"Try a shortcut on a Python loop",
    "speedfind":"Find a list of terms in files",
    "packet":"Run several jobs with Packet",
}


def git(*args):
    return subprocess.check_output(["git",*args], cwd=ROOT).decode("utf-8")


def base_archive(archive):
    if sha256(archive.read_bytes()).hexdigest() != BASE:
        raise ValueError("expected the original Speedups Galaxy 2.0.0 archive")
    files = {}
    with ZipFile(archive) as z:
        for member in z.infolist():
            name = member.filename
            assert name.startswith(VAULT+"/") and ".." not in PurePosixPath(name).parts
            name = name[len(VAULT)+1:]
            if name and not member.is_dir():
                assert name not in files
                files[name] = z.read(member)
    assert len([n for n in files if n.endswith(".md")]) == 650
    return files


def clean(title):
    return re.sub(r"\s+"," ",re.sub(r'[\\/:*?"<>|#^\[\]]', " ", title.replace("`",""))).strip()


def wiki(name,label=None):
    return "[["+name+("|"+label if label and label!=name else "")+"]]"


def note(title, kind, content, group="", **more):
    meta = dict(kind=kind,region="First runs",cssclasses=["sky-note","zone-1"],topic=title,
                subgroup=group or HUB,edition="2.3",**more)
    header = "\n".join(k+": "+json.dumps(v,ensure_ascii=False) for k,v in meta.items())
    return ("---\n"+header+"\n---\n\n"+content.strip()+"\n").encode("utf-8")


def group_for(key):
    if key == "work-queues":
        return 0
    if key.startswith("lattice-sums"):
        return 6
    if key.startswith("first-command/fast-curve"):
        return 5
    for i,g in enumerate(GROUPS):
        if any(key == p or key.startswith(p+"/") for p in g.papers):
            return i
    raise ValueError(key)


def register(files,rev):
    # All inputs are from an explicit revision. No working-vault content is read.
    tree = set(git("ls-tree","-r","--name-only",rev).splitlines())
    changes = set(git("diff","--name-only",OLD,rev,"--",PREFIX).splitlines())
    summaries = {p for p in changes if p in tree and p.endswith("/SUMMARY.md")}
    results = {p for p in changes if p in tree and p.endswith("/RESULTS.md")}
    assert {MIX_PAGE,MIX+"mix.html"} <= tree
    results.add(MIX_PAGE)
    guides = {"speedfind": PREFIX+"first-search/command/stream/RELEASE.md",
              "packet": PREFIX+"formula-sums/native/command/RELEASE.md"}
    manuals = {guides.get(k, f"docs/{k}.md"): k for k in MANUAL}
    docs = set(manuals)
    assert docs <= tree and len(docs) == len(MANUAL)
    assert summaries == {PREFIX+p+"/SUMMARY.md" for g in GROUPS for p in g.papers}
    original = {}
    used = {PurePosixPath(name).stem.casefold() for name in files if name.endswith(".md")}
    for name,raw in files.items():
        if name.endswith(".md"):
            m = re.search(r'(?m)^source_path: "([^"]+)"',raw.decode())
            if m:
                original[m.group(1)] = PurePosixPath(name).stem
    names = dict(original)
    sources = {}
    groups = {}
    categories = {}
    for path in sorted(summaries | results | docs):
        source = git("show",rev+":"+path)
        sources[path] = source
        title = clean(source.splitlines()[0])
        if path in docs:
            slug = manuals[path]
            name = MANUAL[slug]
            groups[path] = next(i for i,g in enumerate(GROUPS) if slug in g.manuals)
            categories[path] = ("Manual","Guides")
        else:
            key = path[len(PREFIX):].rsplit("/",1)[0]
            groups[path] = group_for(key)
            if path in summaries:
                assert len(source) == 4000
                name = title
                categories[path] = ("Report","Reports")
            else:
                name = "Data · "+title
                categories[path] = ("Study","Measurements")
        if name.casefold() in used:
            name = name+" · New edition"
        assert name.casefold() not in used and len(name.encode("utf-8")) < 211
        names[path] = name
        used.add(name.casefold())
    return tree,names,sources,groups,categories


def make_link(rev,path,tree):
    raw,mark,frag = path.partition("#")
    tag = "blob" if raw in tree else "tree"
    return f"{SITE}/{tag}/{rev}/"+quote(raw,safe="/-._~")+(mark+frag if mark else "")


def localize(text,src,names,tree,rev):
    def sub(match):
        label,target = match.groups()
        if ":" in target or target.startswith(("#","/")):
            return match[0]
        raw,sep,frag = target.partition("#")
        path = posixpath.normpath(posixpath.join(posixpath.dirname(src),unquote(raw)))
        assert path in tree or any(item.startswith(path+"/") for item in tree),(src,path)
        if path == MIX+"mix.html":
            return "["+label+"]("+DOWNLOAD+")"
        if path != src and path in names and not sep:
            link = wiki(names[path]," ".join(label.split()))
            before = match.string[match.string.rfind("\n",0,match.start())+1:match.start()]
            return link.replace("|",r"\|") if before.lstrip().startswith("|") else link
        return "["+label+"]("+make_link(rev,path+sep+frag,tree)+")"
    parts = re.split(r"(?ms)(^```[^\n]*\n.*?^```[ \t]*$)",text)
    return "".join(re.sub(r"(?<!!)\[([^\[\]]+)\]\(([^\s()]+)\)",sub,s) if i%2==0 else s
                   for i,s in enumerate(parts))


def assemble(files,rev,art):
    tree,names,sources,groups,categories = register(files,rev)
    links = defaultdict(list)
    for path,(kind,_) in categories.items():
        links[groups[path],kind].append(path)
    for g,group in enumerate(GROUPS):
        links[g,"Report"] = [PREFIX+key+"/SUMMARY.md" for key in group.papers]
    count = lambda kind: sum(value[0]==kind for value in categories.values())
    all_in = len(sources)+len(GROUPS)+3
    card = lambda name: f"{FOLDER}/{name}.md"
    nav = wiki(HUB,"Guide")+"  ·  "+wiki(CHART,"Map")+"  ·  "+wiki("First runs")+"  ·  "+wiki("Start Here","Home")
    files["Artwork/First answer field.jpg"] = (art/"Field.jpg").read_bytes()
    files["Artwork/First answer chart.jpg"] = (art/"First-answer-atlas.jpg").read_bytes()
    files[CHART] = canvas().encode()
    index = ["# First-run measurements", "", nav, "",
             "Each entry includes the recorded results and the original timing boundary. "
             "Start with the question in the group heading. Look for losses as well as the average.", "",
             "A comparison with a checker answers a different question from a fresh launch. "
             "Only compare ratios for the same work and timing boundary.", ""]
    tools = ["# First-run tools by input", "", nav, "",
             "Use the smallest operation that expresses the result you need. These pages work offline. "
             "Links to downloads and original code require a connection.", ""]
    home = ["# First-run field guide", "", "![[First answer chart.jpg|The first answer]]", "",
            wiki(CHART,"Open the map")+"  ·  "+wiki(TOOLS,"Choose a tool")+"  ·  "+wiki(INDEX,"Inspect the numbers"), "",
            f"Browse {count('Report')} reports, {count('Study')} measurement records and "
            f"{count('Manual')} guides. Each bright star represents one report. A circle marks where to start. "
            "The colors identify subjects. Distance from the center has no numerical meaning.", "",
            "## When does a shortcut pay off?", "",
            "Across 384 cases at 30% large requests, 0.44 beat direct Python on all four passes "
            "with imports ready. In the smaller sample of 31 programs timed from launch, direct "
            "Python had the lower total at both sizes. "+wiki(names[MIX_PAGE],"Read the comparison")+
            " or [download the interactive chart]("+DOWNLOAD+"). Open the chart locally to change "
            "the request mix. The chart reads no vault data.", "",
            "## Pick a question", ""]
    for i,g in enumerate(GROUPS):
        anchor = wiki(g.title,g.label)
        home.extend([f"- **{anchor}**  ·  {g.prompt}"])
        papers = links[i,"Report"]
        studies = links[i,"Study"]
        manuals = links[i,"Manual"]
        page = ["# "+g.title, "", nav, "", f"## {g.prompt}", "", g.intro, "",
                "## Reading order", ""]
        for j,path in enumerate(papers,1):
            page.append(f"{j}. "+wiki(names[path]))
        page += ["", "> [!tip] A useful check", "> "+g.caution, "", "## Try it", ""]
        intro = ["## "+g.label,"",anchor+"  ·  "+g.prompt,""]
        tools += intro
        index += intro
        for path in manuals:
            item = "- "+wiki(names[path])
            tools.append(item)
            page.append(item)
        tools.append("")
        page += ["", "## Underlying measurements", ""]
        for path in sorted(studies,key=lambda p:names[p]):
            title = names[path].removeprefix("Data · ")
            page.append("- "+wiki(names[path],title))
            index.append("- "+wiki(names[path],title))
        index.append("")
        page.extend(["","---","",wiki(GROUPS[(i-1)%len(GROUPS)].title,"Previous group")+"  ·  "+
                     wiki(GROUPS[(i+1)%len(GROUPS)].title,"Next group")+"  ·  "+wiki(HUB,"All eight groups")])
        files[card(g.title)] = note(g.title,"Topic","\n".join(page),method=g.label,position=i+1)
    home += ["","## Compare a fast calculation with a fast launch","",
             wiki(names[PREFIX+"blended/SUMMARY.md"],"Start with a box-count example")+
             ". Next compare "+wiki(names[PREFIX+"blended/RESULTS.md"],"arithmetic alone")+" with "+
             wiki(names[PREFIX+"blended/interface/RESULTS.md"],"starting Python and checking the input")+
             ". At eight positions the simple loop is still a good choice.", "",
             "## About this edition", "",
             f"These {all_in} notes extend the original eight regions. The earlier atlas remains a snapshot "
             f"of 650 notes. This supplement comes from [revision {rev[:8]}]({SITE}/tree/{rev}). "
             "The team directory records historical roles. It does not imply that those chats are active.", "",
             wiki("The Galaxy.canvas","Original atlas")+"  ·  "+wiki("Start Here","Home")]
    files[card(HUB)] = note(HUB,"Guide","\n".join(home))
    files[card(TOOLS)] = note(TOOLS,"Guide","\n".join(tools)+nav)
    files[card(INDEX)] = note(INDEX,"Index","\n".join(index)+nav)
    for src,text in sources.items():
        kind,sub = categories[src]
        g = GROUPS[groups[src]]
        link = make_link(rev,src,tree)
        heading,_,body = text.partition("\n")
        title = names[src]
        localnav = wiki(g.title,g.label)+"  ·  "+wiki(HUB,"All eight groups")+"  ·  "+wiki("Start Here","Home")
        related = []
        if kind in ("Study","Report"):
            other = src.rsplit("/",1)[0]+("/SUMMARY.md" if kind=="Study" else "/RESULTS.md")
            if other in categories:
                related.append(wiki(names[other],"Read the report" if kind=="Study" else "Check the measurements"))
        if kind == "Report":
            peers = links[groups[src],"Report"]
            i = peers.index(src)
            if i+1 < len(peers):
                related.append(wiki(names[peers[i+1]],"Next report"))
            else:
                related.append(wiki(GROUPS[(groups[src]+1)%len(GROUPS)].title,"Next group"))
        if src == MIX_PAGE:
            related.append(wiki(names[PREFIX+"ordinary-loops/single-count/SUMMARY.md"],"Read the report"))
        if kind == "Study":
            related.append(wiki(INDEX,"All measurements"))
        if kind == "Manual":
            related.append(wiki(TOOLS,"Other tools"))
        content = [heading, "", localnav, "", localize(body,src,names,tree,rev).strip(), "",
                   "---","","  ·  ".join(related+[f"[Original]({link})"]), "",localnav]
        files[f"{FOLDER}/{sub}/{title}.md"] = note(title,kind,"\n".join(content),g.title,
                                                  source_path=src,original=link,method=g.label)
    def insert(target,pattern,fragment):
        text = files[target].decode()
        assert text.count(pattern)==1
        files[target] = text.replace(pattern,pattern+fragment).encode()
    insert("Start Here.md","# Where would you like to start?\n",
           "\n> [!tip] New in 2.3 · The first answer\n> "+wiki(CHART,"Explore the map")+"  ·  "+
           wiki(HUB,f"Read {count('Report')} reports")+"  ·  "+wiki(TOOLS,"Choose a first-run tool")+"\n> "+wiki(names[MIX_PAGE],"When does the wrapper pay off?")+"  ·  [Download the chart]("+DOWNLOAD+")\n")
    insert("01 First runs/First runs.md","# First runs\n",
           "\n**"+wiki(HUB,"New first-run field guide")+"**  ·  "+wiki(CHART,"Open the new chart")+
           "  ·  "+wiki(INDEX,"See the results")+"\n")
    bookmarks = json.loads(files[".obsidian/bookmarks.json"])
    for entry in (card("Measurements/"+names[MIX_PAGE]),card(HUB),CHART):
        bookmarks["items"].insert(1,dict(type="file",ctime=1798761600000,path=entry))
    files[".obsidian/bookmarks.json"] = (json.dumps(bookmarks,ensure_ascii=False,indent=2)+"\n").encode()
    return all_in


def validate(files,extra):
    page_names = {PurePosixPath(p).stem: p for p in files if p.endswith(".md")}
    filenames = {PurePosixPath(p).name for p in files}
    assert len(page_names)==650+extra
    assert len({p.casefold() for p in page_names}) == len(page_names)
    graph = {name:set() for name in page_names}
    backlinks = {name:set() for name in page_names}
    count = 0
    for name,path in page_names.items():
        body = files[path].decode()
        body = re.sub(r"(?ms)^(`{3,}|~{3,})[^\n]*\n.*?^\1[ \t]*$","",body)
        body = re.sub(r"(`+)[^\n]*?\1","",body)
        for ref in re.findall(r"\[\[([^\]\n]+)\]\]",body):
            dest = ref.split("|")[0].rstrip("\\").partition("#")[0]
            if dest in page_names:
                graph[name].add(dest)
                backlinks[dest].add(name)
            else:
                assert dest in filenames,(path,dest)
            count += 1
        if path.startswith(FOLDER+"/"):
            for url in re.findall(r"\]\(([^()\s]+)\)",body):
                assert url.startswith(("https://","http://","#")),(path,url)
    for network in graph,backlinks:
        active = ["Start Here"]
        found = set()
        while active:
            u = active.pop()
            if u not in found:
                found.add(u)
                active.extend(network[u]-found)
        assert found == set(page_names), sorted(set(page_names)-found)
    canvases = [key for key in files if key.endswith(".canvas")]
    assert len(canvases)==10
    for file in canvases:
        nodes = json.loads(files[file])["nodes"]
        assert len({n["id"] for n in nodes})==len(nodes)
        boxes = []
        for node in nodes:
            if node["type"]=="group":
                assert node["background"] in files
                continue
            targets = re.findall(r"\[\[([^\]\n]+)\]\]",node["text"])
            assert targets
            for s in targets:
                dest = s.split("|")[0]
                assert dest in page_names or dest in filenames,(file,dest)
            if file==CHART:
                x,y,w,h = (node[k] for k in ("x","y","width","height"))
                assert -800<=x<x+w<=800 and -500<=y<y+h<=500
                for a,b,c,d in boxes:
                    assert x+w<=a or a+c<=x or y+h<=b or b+d<=y
                boxes.append((x,y,w,h))
    assert all(v["path"] in files for v in json.loads(files[".obsidian/bookmarks.json"])["items"])
    for key,raw in files.items():
        assert not re.search(rb"(?i)/(?:users|home|private/(?:tmp|var))/|file:///|gh[pours]_",raw),key
        assert not (".." in PurePosixPath(key).parts or key.startswith("/"))
    print(f"Verified {len(page_names)} reachable notes, {count} references, {len(canvases)} canvases")


def archive(files,target):
    with ZipFile(target,"x",compression=ZIP_DEFLATED,compresslevel=9) as z:
        for name,data in sorted(files.items()):
            info = ZipInfo(VAULT+"/"+name,(2027,1,1,0,0,0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info,data,compress_type=ZIP_DEFLATED,compresslevel=9)
    with ZipFile(target) as z:
        assert z.testzip() is None
        assert {p[len(VAULT)+1:]:z.read(p) for p in z.namelist()} == files


REVISION = "35310c436c2e49635a227b239a1f732bb03c221b"


def main():
    if not __debug__:
        raise RuntimeError("keep assertions enabled for the build checks")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True, type=Path, help="unmodified 2.0.0 zip archive")
    parser.add_argument("--output", required=True, type=Path, help="a new folder for the release files")
    parser.add_argument("--artwork", type=Path, help="optional trusted render from this version of art.py")
    args = parser.parse_args()
    dest = args.output.resolve()
    if dest.exists():
        parser.error("--output must be a new folder")
    files = base_archive(args.base)
    with TemporaryDirectory() as scratch:
        work = Path(scratch)
        if args.artwork is None:
            art = work/"art"
            render(art)
        else:
            art = args.artwork.resolve()
        assert (art/CHART).read_text(encoding="utf-8") == canvas()
        extra = assemble(files,REVISION,art)
        assert extra == 146
        validate(files,extra)
        packed = work/"Speedups-Galaxy.zip"
        again = work/"check.zip"
        archive(files,packed)
        archive(files,again)
        assert packed.read_bytes() == again.read_bytes()
        preview = art/"First-answer-atlas.png"
        assert preview.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
        linked = work/"First-answer-atlas.svg"
        linked.write_bytes(interactive(files))
        dest.mkdir(parents=True)
        manifest = []
        calculator = work/CHART_FILE
        calculator.write_bytes(git("show",REVISION+":"+MIX+"mix.html").encode("utf-8"))
        assert b'<script type="application/json" id="measurements">' in calculator.read_bytes()
        for item in (packed,preview,linked,calculator):
            target = dest/item.name
            shutil.copyfile(item,target)
            digest = sha256(target.read_bytes()).hexdigest()
            assert digest == sha256(item.read_bytes()).hexdigest()
            manifest.append(digest+"  "+target.name+"\n")
        (dest/"SHA256SUMS").write_text("".join(manifest),encoding="ascii")
        print("".join(manifest),end="")


if __name__ == "__main__":
    main()
