"""Build the downloadable LoopRun bundles and check every packaged byte."""
from argparse import ArgumentParser
from gzip import GzipFile
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from runpy import run_path
import tarfile

HERE = Path(__file__).resolve().parent
DIST = HERE.parents[2]/"distribution"
SOURCES = {
    "macos-arm64":"5307d1d554a986fe9390651a18d12490d0c983d8b25e3c2b789a820dfac845e2",
    "linux-aarch64":"662e5f7320969f45689562fba3d7b22ae825d5794fe4487a4398956c2607628c",
}


def notices(platform, stepfast):
    if sha256(stepfast.read_bytes()).hexdigest() != SOURCES[platform]:
        raise ValueError("use the matching StepFast 0.2.0 bundle for dependency notices")
    prefix = "stepfast-0.2.0-"+platform+"/"
    with tarfile.open(stepfast) as archive:
        content = {m.name[len(prefix):]:archive.extractfile(m).read()
                   for m in archive if m.isfile() and m.name.startswith(prefix+"notices/")}
    assert "notices/THIRD-PARTY.txt" in content and "notices/SHA256SUMS" in content
    return content


def package(platform, command, stepfast, output):
    validate = run_path(str(DIST/"pack.py"))["validate"]
    prefix = "looprun-0.1.0-"+platform
    files = notices(platform,stepfast)
    files.update({"USAGE.md":(HERE/"USAGE.md").read_bytes(),
                  "fees.py":(HERE/"fees.py").read_bytes(),"looprun":command.read_bytes()})
    magic = b"\xcf\xfa\xed\xfe" if platform=="macos-arm64" else b"\x7fELF"
    if not files["looprun"].startswith(magic):
        raise ValueError("wrong executable format")
    files["SHA256SUMS"] = "".join(sha256(files[k]).hexdigest()+"  "+k+"\n"
                                   for k in sorted(files)).encode("ascii")
    output.mkdir(parents=True,exist_ok=True)
    path = output/(prefix+".tar.gz")
    with path.open("xb") as stream, GzipFile(filename="",mode="wb",compresslevel=9,mtime=0,fileobj=stream) as gz:
        with tarfile.open(mode="w",fileobj=gz,format=tarfile.PAX_FORMAT) as tx:
            for name,data in sorted(files.items()):
                validate(name,data)
                info = tarfile.TarInfo(prefix+"/"+name)
                info.mode = 0o755 if name=="looprun" else 0o644
                info.size = len(data)
                tx.addfile(info,BytesIO(data))
    with tarfile.open(path) as tx:
        assert tx.getnames()==[prefix+"/"+name for name in sorted(files)]
        for member in tx:
            key = member.name[len(prefix)+1:]
            assert member.isfile() and member.mode==(0o755 if key=="looprun" else 0o644)
            assert tx.extractfile(member).read()==files[key]
    print(path.name,len(files),"files",sha256(path.read_bytes()).hexdigest())


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("platform",choices=tuple(SOURCES))
    for key in ("command","stepfast","output"):
        cli.add_argument(key,type=Path)
    opt = cli.parse_args()
    package(opt.platform,opt.command,opt.stepfast,opt.output)
