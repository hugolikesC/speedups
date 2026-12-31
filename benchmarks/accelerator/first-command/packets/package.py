"""Rebuild the measured command archive from an exact binary and local sources."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import gzip
import io
import json
import os
import tempfile
import sys
import tarfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import examples

PROGRAM="speedups-packet"
NAME=PROGRAM+"-1.0.0-macos-arm64"
SHA="31a1c90333b28a076082d21d91f3a7b63efc9350f57e32d95b6024fa29fbe8b8"
SOURCES={
    "first-command":("cmd/packet",),
    "query-command":("engines/AM","solver","schema","command"),
    "range-command":("engines/AY","solver","schema","command"),
    "step-command":("engines/AS","engines/CO","solver","command"),
    "walk-command":("engines/AA","readers/AE","command"),
}


def archive(binary,dest):
    if not __debug__:
        raise RuntimeError("enable assertions")
    raw=binary.read_bytes()
    if sha256(raw).hexdigest()!=SHA:
        raise ValueError("expected the measured executable")
    for turn in (1,2):
        path=HERE/"measurements"/f"commands-{turn}.jsonl"
        if path.exists():
            with path.open(encoding="ascii") as f:
                assert json.loads(f.readline())["files"]["packet"]==SHA
    examples.check(binary.absolute())
    contents={PROGRAM:raw, "README.md":(HERE/"RELEASE.md").read_bytes(),
              "examples.py":(HERE/"examples.py").read_bytes()}
    for module,folders in SOURCES.items():
        base=HERE.parent.parent/module
        contents["source/"+module+"/go.mod"]=(base/"go.mod").read_bytes()
        for item in folders:
            paths=sorted((base/item).glob("*.go"))
            assert paths
            for p in paths:
                assert p.is_file() and not p.is_symlink()
                contents["source/"+p.relative_to(HERE.parent.parent).as_posix()]=p.read_bytes()
    for name,data in examples.files():
        contents["examples/"+name]=data
    for path,data in contents.items():
        assert not Path(path).is_absolute() and ".." not in Path(path).parts and len(path)<80
        assert all(token not in data for token in (os.fsencode(Path.home()),os.fsencode(tempfile.gettempdir()),b".codex"))
    contents["CHECKSUMS.txt"]="".join(sha256(data).hexdigest()+"  "+name+"\n"
        for name,data in sorted(contents.items())).encode("ascii")

    def make():
        stream=io.BytesIO()
        with tarfile.open(fileobj=stream,mode="w",format=tarfile.USTAR_FORMAT) as archive:
            for name,data in sorted(contents.items()):
                info=tarfile.TarInfo(NAME+"/"+name)
                info.mtime=0
                info.mode=0o755 if name==PROGRAM else 0o644
                info.size=len(data)
                archive.addfile(info,io.BytesIO(data))
        return gzip.compress(stream.getvalue(),compresslevel=9,mtime=0)
    blob=make()
    assert make()==blob
    dest.mkdir(exist_ok=True,parents=True)
    file=dest/(NAME+".tar.gz")
    file.write_bytes(blob)
    (dest/"SHA256SUMS").write_text(sha256(blob).hexdigest()+"  "+file.name+"\n")
    print(file.name,len(blob),"bytes",len(contents),"files")


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("binary",type=Path)
    p.add_argument("dest",type=Path)
    args=p.parse_args()
    archive(args.binary,args.dest)
