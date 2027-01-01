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

PROGRAM="speedups-curve"
NAME=PROGRAM+"-1.1.0-macos-arm64"
SHA="6523546f18711a1e2053969f21b0a5cc7518725d17454e21fee3eae99b2656d2"


def archive(binary,dest,license_path):
    if not __debug__:
        raise RuntimeError("enable assertions")
    raw=binary.read_bytes()
    if sha256(raw).hexdigest()!=SHA:
        raise ValueError("expected the measured executable")
    for turn in (1,2):
        path=HERE/"measurements"/f"single-{turn}.jsonl"
        if path.exists():
            with path.open(encoding="ascii") as f:
                assert json.loads(f.readline())["binaries"][1]==SHA
    examples.check(binary.absolute())
    contents={PROGRAM:raw, "README.md":(HERE/"RELEASE.md").read_bytes(),
              "examples.py":(HERE/"examples.py").read_bytes()}
    contents["source/go.mod"]=b"module speedups.local/first\n\ngo 1.23.0\n"
    for group,files in (("curve",("curve.go","polynomial.go","read.go","curve_test.go")),
                        ("cmd/curve",("main.go","main_test.go"))):
        for item in files:
            contents["source/"+group+"/"+item]=(HERE.parent/group/item).read_bytes()
    license_bytes=license_path.read_bytes()
    if not license_bytes.startswith(b"Copyright 2009 The Go Authors."):
        raise ValueError("supply the Go standard library license")
    contents["GO-LICENSE.txt"]=license_bytes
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
