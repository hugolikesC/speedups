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
NAME=PROGRAM+"-1.3.0-macos-arm64"
SHA="19ef9adeb280e6831684a42c20331ebb35eb19c2393e8d051ea5bbd335b934bd"
SOURCES={
    "first-command":("cmd/formula","formula","curve","rounded","edge","region",),
    "query-command":("engines/AM","solver","schema","command"),
    "range-command":("engines/AY","solver","schema","command"),
    "step-command":("engines/AS","engines/CO","solver","command"),
    "walk-command":("engines/AA","readers/AE","command"),
}


def archive(binary,dest,license_path):
    if not __debug__:
        raise RuntimeError("enable assertions")
    raw=binary.read_bytes()
    if sha256(raw).hexdigest()!=SHA:
        raise ValueError("expected the measured executable")
    for turn in (1,2):
        for version in ("313","315"):
            with (HERE/"measurements"/f"packet-{version}-{turn}.jsonl").open() as f:
                assert json.loads(f.readline())["binaries"]["speedups-packet"]==SHA
        for group in ("grid","paired","legacy"):
            with (HERE/"measurements"/f"earlier-{group}-{turn}.jsonl").open() as f:
                assert json.loads(f.readline())["binaries"][1]==SHA
    examples.check(binary.absolute())
    contents={PROGRAM:raw, "README.md":(HERE/"RELEASE.md").read_bytes(),
              "examples.py":(HERE/"examples.py").read_bytes()}
    license_bytes=license_path.read_bytes()
    if not license_bytes.startswith(b"Copyright 2009 The Go Authors."):
        raise ValueError("supply the matching Go standard library license")
    contents["GO-LICENSE.txt"]=license_bytes
    for module,folders in SOURCES.items():
        base=HERE.parents[2]/module
        contents["source/"+module+"/go.mod"]=(base/"go.mod").read_bytes()
        for item in folders:
            paths=sorted((base/item).glob("*.go"))
            assert paths
            for p in paths:
                assert p.is_file() and not p.is_symlink()
                contents["source/"+p.relative_to(HERE.parents[2]).as_posix()]=p.read_bytes()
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
    p.add_argument("go_license",type=Path)
    args=p.parse_args()
    archive(args.binary,args.dest,args.go_license)
