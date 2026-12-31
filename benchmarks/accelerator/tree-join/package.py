"""Package an already built, verified copy of the measured Apple Silicon command."""
from pathlib import Path
from hashlib import sha256
import gzip
import io
import json
import tarfile
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parents[2]/"speedups")]
import examples
from joins import pack_join, join_sql
import wire


def archive(binary, dest):
    if not __debug__:
        raise ValueError("enable assertions")
    name = "speedups-join-1.0.0-macos-arm64"
    image = binary.read_bytes()
    for f in ("join-1", "join-2"):
        with (HERE / "measurements" / (f+".jsonl")).open() as m:
            assert sha256(image).hexdigest() == json.loads(m.readline())["binary"]
    contents = {"README.md":(HERE/"RELEASE.md").read_bytes(),"speedups-join":image}
    contents["joins.py"]=(HERE.parents[2]/"speedups"/"joins.py").read_bytes()
    contents["examples.py"]=(HERE/"examples.py").read_bytes()
    for path in [HERE/"native"/(f+".rs") for f in ("main","engines","enumerate")] + sorted((HERE/"native").glob("*/candidate.rs")):
        contents[path.relative_to(HERE).as_posix()] = path.read_bytes()
    assert sum(p.endswith("/candidate.rs") for p in contents)==8
    for tag, args, expected in examples.cases():
        contents[f"examples/{tag}.jt"]=pack_join(*args)
        contents[f"examples/{tag}.out"]=wire.encode(expected)
        contents[f"examples/{tag}.sql"]=(join_sql(args[1],args[2])+"\n").encode("ascii")
    contents["CHECKSUMS.txt"] = "".join(sha256(contents[k]).hexdigest()+"  "+k+"\n"
                                     for k in sorted(contents)).encode()
    def make():
        buf=io.BytesIO()
        with tarfile.open(fileobj=buf,mode="w",format=tarfile.USTAR_FORMAT) as tar:
            for path, raw in sorted(contents.items()):
                info=tarfile.TarInfo(name+"/"+path)
                info.mtime=0
                info.mode=0o755 if path=="speedups-join" else 0o644
                info.size=len(raw)
                tar.addfile(info,io.BytesIO(raw))
        return gzip.compress(buf.getvalue(),compresslevel=9,mtime=0)
    packed=make()
    assert packed==make()
    dest.mkdir(exist_ok=True,parents=True)
    outfile=dest/(name+".tar.gz")
    outfile.write_bytes(packed)
    (dest/"SHA256SUMS").write_text(sha256(packed).hexdigest()+"  "+outfile.name+"\n")
    print(outfile.name, len(packed), "bytes,",len(contents),"files")


if __name__=="__main__":
    archive(Path(sys.argv[1]),Path(sys.argv[2]))
