"""Rebuild the measured command archive from an exact binary and local sources."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import gzip
import io
import json
import os
import tempfile
from subprocess import PIPE,run
import tarfile

HERE=Path(__file__).resolve().parent
PROGRAM="speedfind"
NAME=PROGRAM+"-1.1.0-macos-arm64"
SHA="be8e871dcf8fc6dc82c7eec8d8bec472b25807a56d632893cd1acffaeab86ef8"
SOURCES=("decision.go","main.go","main_test.go","numbers.go","output.go","output_test.go",
         "pairs.go","stride.go","trie.go")


def check(binary):
    inputs=["examples/"+s+".txt" for s in ("terms","day","night")]
    for flags,example in (([],"numbers"),(["--labels"],"labels")):
        out=run([str(binary.resolve()),*flags,*inputs],cwd=HERE,stdout=PIPE,stderr=PIPE,check=True)
        assert not out.stderr and out.stdout==(HERE/"examples"/(example+".txt")).read_bytes()


def archive(binary,dest,license_path):
    if not __debug__:
        raise RuntimeError("enable assertions")
    raw=binary.read_bytes()
    if sha256(raw).hexdigest()!=SHA:
        raise ValueError("expected the measured executable")
    for turn in (1,2):
        for group,key in (("stream","identity"),("memory","binary")):
            path=HERE/"measurements"/f"{group}-{turn}.jsonl"
            with path.open(encoding="ascii") as f:
                assert json.loads(f.readline())[key]["speedfind"]==SHA
    check(binary)
    contents={PROGRAM:raw,"README.md":(HERE/"RELEASE.md").read_bytes(),
              "source/go.mod":(HERE.parent/"go.mod").read_bytes()}
    for name in SOURCES:
        contents["source/"+name]=(HERE/name).read_bytes()
    for name in ("terms","day","night","numbers","labels"):
        key="examples/"+name+".txt"
        contents[key]=(HERE/key).read_bytes()
    license_bytes=license_path.read_bytes()
    if not license_bytes.startswith(b"Copyright 2009 The Go Authors."):
        raise ValueError("supply the matching Go standard library license")
    contents["GO-LICENSE.txt"]=license_bytes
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
