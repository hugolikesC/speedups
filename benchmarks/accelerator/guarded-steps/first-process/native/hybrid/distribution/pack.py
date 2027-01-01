"""Build one binary bundle and one CPython wheel from checked local artifacts."""
from argparse import ArgumentParser
from base64 import urlsafe_b64encode
from csv import writer
from gzip import GzipFile
from hashlib import sha256
from io import BytesIO, StringIO
from pathlib import Path, PurePosixPath
import tarfile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
ENGINE = HERE.parent
VERSION = "0.2.0"
DIST = "speedups_stepfast-" + VERSION
URL = "https://github.com/hugolikesC/speedups"
PLATFORMS = {
    "macos-arm64": ("macosx_11_0_arm64", "libstepfast.dylib"),
    "linux-aarch64": ("linux_aarch64", "libstepfast.so"),
}
COMMANDS = ("stepfast", "steprun")
# Reject the packaging host's actual absolute roots as well as common
# accidental credential and home-directory markers on cross-built inputs.
FORBIDDEN = (str(Path.home()).encode() + b"/", str(HERE).encode(), b"/var/folders/",
             b"/home/", b"/private/", b".codex", b"github_pat", b"ghp_", b"PRIVATE KEY-----",
             b"/" + b"Users" + b"/")


def validate(name, data):
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts or "\\" in name or str(path) != name:
        raise ValueError("invalid artifact path")
    if any(needle in data for needle in FORBIDDEN):
        raise ValueError("local information detected in " + name)
    return data


def tar(path, files, prefix):
    with path.open("xb") as dest, GzipFile(filename="", fileobj=dest, mode="wb", mtime=0) as gz:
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


def wheel(path, tag, modules, notices):
    info = DIST + ".dist-info/"
    record = info + "RECORD"
    metadata = ("Metadata-Version: 2.1\nName: speedups-stepfast\nVersion: " + VERSION +
                "\nSummary: First-use checked integer loops for CPython\n"
                "Requires-Python: >=3.10\nProject-URL: Source, " + URL +
                "\nProject-URL: Release, " + URL + "/releases/tag/stepfast-v" + VERSION +
                "\nDescription-Content-Type: text/markdown\n\n")
    content = {**modules, **{info+"licenses/"+k: v for k, v in notices.items()}}
    content[info+"METADATA"] = metadata.encode() + (HERE/"USAGE.md").read_bytes()
    content[info+"WHEEL"] = ("Wheel-Version: 1.0\nGenerator: stepfast-pack\n"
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
        for name, data in content.items():
            entry = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            entry.compress_type = ZIP_DEFLATED
            archive.writestr(entry, data)
    with ZipFile(path) as archive:
        assert archive.testzip() is None and set(archive.namelist()) == set(content)
        assert all(archive.read(k) == data for k, data in content.items())


def package(platform, binary, python, licenses, destination):
    host, library = PLATFORMS[platform]
    tag = "cp310-abi3-" + host
    metadata = {}
    for line in (licenses/"SHA256SUMS").read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        validate(name, b"")
        assert name not in metadata
        metadata[name] = (licenses/name).read_bytes()
        assert sha256(metadata[name]).hexdigest() == digest
    assert "THIRD-PARTY.txt" in metadata and "rust/COPYRIGHT-library.html" in metadata
    metadata["SHA256SUMS"] = (licenses/"SHA256SUMS").read_bytes()
    modules = {k: (python/k).read_bytes() for k in (library, "stepfast_native.abi3.so", "stepfast.py")}
    assert modules[library] == (binary/library).read_bytes()
    assert modules["stepfast.py"] == (ENGINE/"stepfast.py").read_bytes()
    modules["instant_loop.py"] = (ENGINE/"binding/ordinary/instant_loop.py").read_bytes()
    files = {**modules, **{k: (binary/k).read_bytes() for k in COMMANDS},
             **{"notices/"+k: v for k, v in metadata.items()}}
    for k in ("USAGE.md", "example.py", "position.py"):
        files[k] = (HERE/k).read_bytes()
    files["stepfast.h"] = (ENGINE/"binding/stepfast.h").read_bytes()
    files["SHA256SUMS"] = "".join(
        f"{sha256(data).hexdigest()}  {k}\n" for k, data in sorted(files.items())).encode()
    destination.mkdir(parents=True, exist_ok=True)
    prefix = "stepfast-" + VERSION + "-" + platform
    tar(destination/(prefix+".tar.gz"), files, prefix)
    wheel(destination/(DIST+"-"+tag+".whl"), tag, modules, metadata)
    for f in sorted(destination.iterdir()):
        if f.is_file():
            print(sha256(f.read_bytes()).hexdigest(), f.name, f.stat().st_size)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("platform", choices=PLATFORMS)
    cli.add_argument("binaries", type=Path)
    cli.add_argument("python", type=Path)
    cli.add_argument("notices", type=Path)
    cli.add_argument("destination", type=Path)
    opt = cli.parse_args()
    package(opt.platform, opt.binaries, opt.python, opt.notices, opt.destination)
