"""Build one binary bundle and one CPython wheel from checked local artifacts."""
from argparse import ArgumentParser
from base64 import urlsafe_b64encode
from csv import writer
from gzip import GzipFile
from hashlib import sha256
from io import BytesIO, StringIO
from pathlib import Path
from runpy import run_path
import json
import tarfile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
VERSION = "0.3.0"
DIST = "speedups_firststep-" + VERSION
URL = "https://github.com/hugolikesC/speedups"
BASE = HERE.parent
ENGINE = BASE.parent/"first-process/native/hybrid"
LOOPS = ENGINE/"binding/ordinary/command"
LIBRARY = "firststep.abi3.so"
COMMANDS = ("firststep",)
PLATFORMS = {"macos-arm64":"macosx_11_0_arm64", "linux-aarch64":"linux_aarch64"}
validate = run_path(str(ENGINE/"distribution/pack.py"))["validate"]
notices = run_path(str(LOOPS/"package.py"))["notices"]


def tar(path, files, prefix):
    with path.open("xb") as dest, GzipFile(filename="", fileobj=dest, mode="wb", compresslevel=9, mtime=0) as gz:
        with tarfile.open(mode="w", fileobj=gz, format=tarfile.PAX_FORMAT) as archive:
            for name, data in sorted(files.items()):
                validate(name, data)
                info = tarfile.TarInfo(prefix + "/" + name)
                info.mode = 0o755 if name in COMMANDS else 0o644
                info.size = len(data)
                archive.addfile(info, BytesIO(data))
    with tarfile.open(path) as check:
        assert len(check.getmembers()) == len(files)
        for member in check:
            key = member.name.removeprefix(prefix + "/")
            assert member.isfile() and check.extractfile(member).read() == files[key]
            assert member.mode == (0o755 if key in COMMANDS else 0o644)


def wheel(path, tag, modules, notices):
    info = DIST + ".dist-info/"
    record = info + "RECORD"
    metadata = ("Metadata-Version: 2.1\nName: speedups-firststep\nVersion: " + VERSION +
                "\nSummary: Checked first-use integer loops, byte scans and step rules for CPython\n"
                "Requires-Python: >=3.10\nProject-URL: Source, " + URL +
                "\nProject-URL: Release, " + URL + "/releases/tag/firststep-v" + VERSION +
                "\nDescription-Content-Type: text/markdown\n\n")
    content = {**modules, **{info+"licenses/"+k: v for k, v in notices.items()}}
    content[info+"METADATA"] = metadata.encode() + (HERE/"USAGE.md").read_bytes()
    content[info+"WHEEL"] = ("Wheel-Version: 1.0\nGenerator: firststep-pack\n"
                             "Root-Is-Purelib: false\nTag: " + tag + "\n").encode()
    formatted = StringIO(newline="")
    table = writer(formatted, lineterminator="\n")
    for name, data in sorted(content.items()):
        validate(name, data)
        digest = urlsafe_b64encode(sha256(data).digest()).rstrip(b"=").decode("ascii")
        table.writerow((name, "sha256="+digest, str(len(data))))
    table.writerow((record, "", ""))
    content[record] = formatted.getvalue().encode()
    with ZipFile(path, "x") as archive:
        for name, data in sorted(content.items()):
            entry = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            entry.compress_type = ZIP_DEFLATED
            archive.writestr(entry, data)
    with ZipFile(path) as archive:
        assert archive.testzip() is None and set(archive.namelist()) == set(content)
        assert all(archive.read(k) == data for k, data in content.items())


def package(platform, commands, extension, reference, destination):
    tag = "cp310-abi3-" + PLATFORMS[platform]
    license_files = notices(platform, reference)
    libraries = {k.removeprefix("notices/"): v for k, v in license_files.items()}
    for line in libraries["SHA256SUMS"].decode("utf-8").splitlines():
        digest, name = line.split("  ", 1)
        assert sha256(libraries[name]).hexdigest() == digest
    tools = {k: (commands/k).read_bytes() for k in COMMANDS}
    tools[LIBRARY] = (extension/LIBRARY).read_bytes()
    root = HERE if platform == "macos-arm64" else HERE/"linux"
    for turn in (1,2):
        with (root/f"measurements/pass-{turn}.jsonl").open(encoding="ascii") as stream:
            pins = json.loads(next(stream))["binaries"]
        for k, data in tools.items():
            label = "new" if k == LIBRARY else "combined"
            if sha256(data).hexdigest() != pins[label]:
                raise ValueError("different from measured binary " + k)
    files = {**tools, **license_files}
    files["reading.py"] = (HERE/"reading.py").read_bytes()
    files["USAGE.md"] = (HERE/"USAGE.md").read_bytes()
    files.update({name: (BASE/name).read_bytes() for name in ("example.py","marks.py")})
    files["fees.py"] = (LOOPS/"fees.py").read_bytes()
    files["position.py"] = (ENGINE/"distribution/position.py").read_bytes()
    files["SHA256SUMS"] = "".join(
        f"{sha256(data).hexdigest()}  {k}\n" for k, data in sorted(files.items())).encode()
    destination.mkdir(parents=True, exist_ok=True)
    prefix = "firststep-" + VERSION + "-" + platform
    tar(destination/(prefix+".tar.gz"),files,prefix)
    wheel(destination/(DIST+"-"+tag+".whl"), tag, {LIBRARY:tools[LIBRARY]}, libraries)
    for p in sorted(destination.iterdir()):
        if p.is_file():
            print(sha256(p.read_bytes()).hexdigest(),p.name,p.stat().st_size)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("platform",choices=PLATFORMS)
    for key in ("commands","extension","reference","destination"):
        cli.add_argument(key,type=Path)
    opt = cli.parse_args()
    package(opt.platform,opt.commands,opt.extension,opt.reference,opt.destination)
