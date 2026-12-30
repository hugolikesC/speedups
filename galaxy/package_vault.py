"""Create a deterministic archive of a new, unused Speedups Galaxy vault."""
from collections import Counter
from pathlib import Path
from hashlib import sha256
import json, re, sys, zipfile, tempfile

def zipped(folder, target):
    files = sorted(p for p in folder.rglob('*') if p.is_file())
    assert all(not p.is_symlink() for p in folder.rglob('*'))
    names = [p.relative_to(folder.parent).as_posix() for p in files]
    assert len(set(s.casefold() for s in names)) == len(names)
    assert all(not s.startswith('/') and '..' not in Path(s).parts for s in names)
    assert not target.exists()
    with zipfile.ZipFile(target,'x', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as a:
        for p,s in zip(files,names):
            item=zipfile.ZipInfo(s,(2026,12,31,0,0,0))
            item.create_system=3
            item.external_attr=0o100644<<16
            a.writestr(item,p.read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
    with zipfile.ZipFile(target) as a, tempfile.TemporaryDirectory() as t:
        assert a.testzip() is None and a.namelist()==names
        a.extractall(t)
        for p,s in zip(files,names):
            assert (Path(t)/s).read_bytes()==p.read_bytes()
    print(len(names),target.name,target.stat().st_size,sha256(target.read_bytes()).hexdigest())

def check(v):
    assert v.name=='Speedups Galaxy'
    files=[p for p in v.rglob('*') if p.is_file()]
    notes=list(v.rglob('*.md'))
    assert sorted(p.name for p in (v/'.obsidian').iterdir())==sorted(['app.json','appearance.json','core-plugins.json','bookmarks.json','graph.json','snippets','templates.json','workspace.json','community-plugins.json'])
    assert not json.loads((v/'.obsidian/community-plugins.json').read_text())
    assert {p.suffix for p in files} == {'.json','.md','.png','.jpg','.css','.base','.canvas'}
    assert not any(p.name.startswith('.') for p in files)
    txt='\n'.join(p.read_text() for p in files if p.suffix not in ('.png','.jpg'))
    assert not re.search(r'(?i)(?:^|[\s"=])/(?:Users|private|tmp|home)/|[.]codex|[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}|gh[pousr]_|github_[a-z]+_|<script|<iframe|<object |javascript:|@import\s|url\(',txt)
    assert len(notes)==650, len(notes)
    kinds=Counter(re.search(r'(?m)^kind: "([^"]+)"',p.read_text())[1] for p in notes)
    for k,n in [('Report',250),('Subgroup',58),('Questions',6),('Path',6),('Update',10),('Lesson',5),('Guide',20),('Review',5),('Study',45),('Team',151),('Manual',47)]:
        assert kinds[k]==n, (k,n,kinds)
    assert len(set(p.stem.casefold() for p in notes))==len(notes)
    roster=sorted((int(re.search(r'(?m)^position: (\d+)',p.read_text())[1]),p.stem) for p in notes if 'kind: "Team"\n' in p.read_text()[:200])
    assert [x[0] for x in roster]==list(range(151))
    assert [x[1] for x in roster]==['LEADER']+['Team '+(chr(64+i//26) if i>=26 else '')+chr(65+i%26) for i in range(150)]
    assert (v/'Artwork/First light.jpg').stat().st_size<=192*1024
    assert len(list((v/'Artwork').iterdir()))==12
    assert len(list(v.glob('*.canvas')))==9
    assert sum(p.stat().st_size for p in files)<10_822_203
    print('Verified roster, content and file types',len(files))
if __name__=='__main__':
    folder=Path(sys.argv[1])
    check(folder)
    zipped(folder,Path(sys.argv[2]))
