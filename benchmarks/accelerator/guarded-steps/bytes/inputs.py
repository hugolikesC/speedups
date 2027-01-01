"""Build immutable input bytes from existing public code and fixed random seeds."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from random import Random
from subprocess import run, PIPE
from io import BytesIO
import tarfile

HERE=Path(__file__).resolve().parent
REVISION="56c27d16e5b0ec2e0df1d048e183d14c94180b07"
TREE="benchmarks/accelerator/ordinary-loops"
N=1_000_000
SIZES={"source":N,"uniform":N,"tiny":64}


def public_source():
    # Archive the fixed commit so future changes to the folder cannot leak
    # into a reproduction. No private worktree files are read.
    raw=run(["git","archive","--format=tar",REVISION+":"+TREE],
            cwd=HERE.parents[3],stdout=PIPE,check=True).stdout
    with tarfile.open(fileobj=BytesIO(raw),mode="r:") as archive:
        ordered=sorted(m.name for m in archive if m.isfile() and m.name.endswith(".py"))
        source=bytearray()
        for name in ordered:
            source.extend(archive.extractfile(name).read())
            if len(source)>=N:
                return bytes(source[:N])
    raise ValueError("insufficient source bytes")


def expected():
    return {f:digest for digest,f in (line.split() for line in
            (HERE/"data.sha256").read_text(encoding="ascii").splitlines())}


def create(folder):
    source=public_source()
    folder.mkdir(parents=True,exist_ok=True)
    for turn in (1,2):
        rng=Random(8071203+turn)
        for group,data in (("source",source),("uniform",rng.randbytes(N)),
                           ("tiny",rng.randbytes(64))):
            path=folder/f"{group}-{turn}.bin"
            with path.open("xb") as stream:
                stream.write(data)
    return verify(folder)


def verify(folder):
    items={}
    for turn in (1,2):
        for group,n in SIZES.items():
            path=folder/f"{group}-{turn}.bin"
            data=path.read_bytes()
            if len(data)!=n:
                raise ValueError(str(path))
            items[path.name]=sha256(data).hexdigest()
    if items!=expected():
        raise ValueError("input checksum mismatch")
    return items


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    for name,digest in create(args.output).items():
        print(digest,name)
