"""Inspect trusted local speedups-lab platform wheels and stage an offline install."""
from base64 import urlsafe_b64encode
import csv
from hashlib import sha256
from pathlib import Path
import re
from zipfile import ZipFile


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def inspect_wheel(path, py):
    """Return content fingerprints. py is e.g. '313' or '315'."""
    path = Path(path)
    tag = f"cp{py}-cp{py}-macosx_11_0_arm64"
    match = re.fullmatch(r"speedups_lab-([0-9]+\.[0-9]+\.[0-9]+)-" + tag + r"\.whl", path.name)
    need(match and path.is_file(), "native wheel name")
    version = match[1]
    info = f"speedups_lab-{version}.dist-info/"
    extension = f"speedups/_fused.cpython-{py}-darwin.so"
    raw = path.read_bytes()
    from io import BytesIO
    with ZipFile(BytesIO(raw)) as archive:
        names = archive.namelist()
        need(len(names) == len(set(names)), "duplicate wheel entries")
        sources = {n for n in names if re.fullmatch(r"speedups/\w+\.(py|c)", n)}
        metadata = {info + n for n in ("METADATA", "RECORD", "top_level.txt", "WHEEL")}
        need(set(names) == sources | metadata | {extension}, "unexpected wheel entries")
        blobs = {n: archive.read(n) for n in names}
    need({"speedups/first.py", "speedups/accelerator.py", "speedups/fused.c"} <= sources
         and blobs[extension], "incomplete wheel")
    headers = blobs[info + "METADATA"].decode().split("\n\n", 1)[0].splitlines()
    need("Version: " + version in headers and "Name: speedups-lab" in headers, "wheel metadata")
    fields = blobs[info + "WHEEL"].decode().splitlines()
    need([s for s in fields if s.startswith("Tag:")] == ["Tag: " + tag] and
         [s for s in fields if s.startswith("Root-Is-Purelib:")] == ["Root-Is-Purelib: false"],
         "unexpected platform tag")
    record = info + "RECORD"
    expected = []
    for name, data in blobs.items():
        value = urlsafe_b64encode(sha256(data).digest()).rstrip(b"=").decode("ascii")
        expected.append([name, "", ""] if name == record else [name, "sha256=" + value, str(len(data))])
    need(sorted(csv.reader(blobs[record].decode().splitlines())) == sorted(expected), "wheel RECORD")
    return dict(filename=path.name, version=version, sha256=digest(raw),
                sources={n: digest(blobs[n]) for n in sorted(sources)},
                extension=extension, extension_sha256=digest(blobs[extension]))


def package_hashes(package):
    package = Path(package)
    return {"speedups/" + f.name: digest(f.read_bytes()) for f in package.iterdir()
            if f.is_file() and f.suffix in (".py", ".c")}


def check_package(package, sources):
    need(package_hashes(package) == sources, "Python or C source mismatch")
