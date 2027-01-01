"""Check overlap, alignment and boundary cases outside the timing loop."""
from argparse import ArgumentParser
from pathlib import Path
import runpy
from subprocess import run,PIPE
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT))
from documents import NAMES,verify
import json


def extra(seed):
    for i,name in enumerate(NAMES):
        make=runpy.run_path(str(HERE/"cases"/name/"cases.py"))["cases"]
        batch=list(make(seed+i))
        assert len(batch)==6 and batch==list(make(seed+i)), name
        assert len(set(batch))==6,name
        assert sum(len(w)>=256 for _,w in batch)>=2,name
        for j,(files,words) in enumerate(batch):
            verify(files,words)
            assert 1<=len(files)<=64 and 24000<=sum(map(len,files))<=72000,(name,j)
            assert sum(map(len,words))<=64000,(name,j)
            assert not any(b"\n" in w or b"\r" in w for w in words),(name,j)
            yield name,j,files,words


def check(binary):
    count=0
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        for turn,seed in enumerate((8195,123410)):
            for key,j,files,words in extra(seed):
                names=[f"source-{i}" for i in range(len(files))]
                for name,doc in zip(names,files,strict=True):
                    (root/name).write_bytes(doc)
                separator=b"\r\n" if turn==1 else b"\n"
                (root/"terms").write_bytes(separator.join(words)+separator)
                expect=[[k+1 for k,term in enumerate(words) if term in f] for f in files]
                assert any(expect) and any(len(row)<len(words) for row in expect),(key,j)
                wanted=(json.dumps(expect,separators=(",",":"))+"\n").encode("ascii")
                got=run([binary.resolve(),"terms",*names],cwd=root,stdout=PIPE,stderr=PIPE)
                assert got.returncode==0 and not got.stderr and got.stdout==wanted,(key,j,seed)
                count+=1
    assert count==288
    print("Verified",count,"separate search launches with LF and CRLF lists")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p=ArgumentParser(description=__doc__)
    p.add_argument("binary",type=Path)
    check(p.parse_args().binary)
