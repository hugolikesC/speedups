"""Build the 540-note edition in a fresh directory using the locked Git tree."""
from pathlib import Path
from hashlib import sha256
from tempfile import TemporaryDirectory
import argparse
import json
import re
import shutil
import subprocess
import sys
import tarfile

REVISION='2a47e8026cb75a6084d18a41557dd2f7ebdb2070'
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
PYTHON=[sys.executable,'-I','-B','-S']

def validate_notes(vault):
    markdown=list(vault.rglob('*.md'))
    all_files=list(vault.rglob('*'))
    assert len(markdown)==540
    filenames={p.name for p in all_files if p.is_file()}
    stems={p.stem for p in markdown}
    assert len(stems)==len(markdown)
    g={s:set() for s in stems}
    h={s:set() for s in stems}
    for p in markdown:
        # JSON examples can contain two adjacent array brackets.
        body=re.sub(r'(?ms)^(\x60{3,}|~{3,})[^\n]*\n.*?^\1[ \t]*$', '',p.read_text())
        body=re.sub(r'(\x60+)[^\n]*?\1','',body)
        for expr in re.findall(r'\[\[([^\]\n]+)\]\]',body):
            name=expr.split('|')[0].rstrip('\\').partition('#')[0]
            if name in stems:
                g[p.stem].add(name)
                h[name].add(p.stem)
            else:
                assert name in filenames,(p.name,name)
    for links in (g,h):
        todo=['Start Here']
        seen=set()
        while todo:
            s=todo.pop()
            if s not in seen:
                todo.extend(links[s])
                seen.add(s)
        assert seen==stems,sorted(stems-seen)
    print('All notes link to and from the home note by one or more steps.')
    canvas=json.loads((vault/'The Galaxy.canvas').read_text())
    assert len(canvas['nodes'])==11
    for node in canvas['nodes']:
        if node['type']=='group':
            assert (vault/node['background']).is_file()
        else:
            name,=re.findall(r'\[\[([^\]\n]+)\]\]',node['text'])
            assert name.split('|')[0] in stems|filenames

def run(target):
    assert __debug__
    if sys.version_info<(3,12):
        raise SystemExit('Use Python 3.12 or newer.')
    if not shutil.which('node'):
        raise SystemExit('Node is required to draw the star field.')
    if target.exists() or target.is_symlink():
        raise SystemExit('Choose an unused output path to keep your work intact.')
    target.parent.mkdir(exist_ok=True,parents=True)
    with TemporaryDirectory(dir=target.parent,prefix='galaxy-build-') as tmp:
        temp=Path(tmp)
        src=temp/'snapshot'
        gen=temp/'generator'
        out=temp/'out'
        src.mkdir()
        out.mkdir()
        subprocess.run(['git','archive','--format=tar','--output',temp/'source.tar',REVISION],cwd=ROOT,check=True)
        with tarfile.open(temp/'source.tar','r') as t:
            t.extractall(src,filter='data')
        gen.mkdir()
        files=['build.py','ranking.py','regions.json','guides.json','sky.js','render_maps.py',
               'galaxy.css','linked_atlas.py','releases.json','teams.py','package_vault.py','board.base.txt']
        for f in files:
            shutil.copyfile(HERE/f,gen/f)
        shutil.copytree(HERE/'input',gen/'input')
        subprocess.run([*PYTHON,gen/'teams.py',src,gen/'teams.json'],check=True)
        subprocess.run(['node',gen/'sky.js'],check=True)
        vault=out/'Speedups Galaxy'
        subprocess.run([*PYTHON,gen/'build.py',src,vault,REVISION],check=True)
        validate_notes(vault)
        subprocess.run([*PYTHON,gen/'linked_atlas.py',vault,out/'Speedups-Galaxy.svg'],check=True)
        subprocess.run([*PYTHON,gen/'package_vault.py',vault,out/'Speedups-Galaxy.zip'],check=True)
        shutil.copyfile(vault/'Artwork/Atlas.png',out/'Galaxy-Atlas.png')
        files=sorted(['Galaxy-Atlas.png','Speedups-Galaxy.zip','Speedups-Galaxy.svg'])
        (out/'SHA256SUMS').write_text(''.join(sha256((out/p).read_bytes()).hexdigest()+'  '+p+'\n' for p in files))
        if target.exists():
            raise SystemExit('Destination created by another process.')
        out.rename(target)
        print('Created',target)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path,help='A new directory outside the existing vault')
    if not __debug__:
        raise SystemExit('Run the build without Python optimization flags.')
    run(p.parse_args().output.absolute())
