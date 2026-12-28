"""Inspect trusted local speedups-lab platform wheels and stage an offline install."""
from base64 import urlsafe_b64encode
import csv
from hashlib import sha256
from pathlib import Path
import py_compile
import re
from shutil import which
from subprocess import DEVNULL, run
import sys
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


def environment(root):
    """Keep interpreter and compiler search paths free of user settings."""
    return dict(PATH="/usr/bin:/bin:/usr/sbin:/sbin", LC_ALL="C", HOME=str(root),
                TMPDIR=str(root), PYTHONHASHSEED="762931")


def install(root, path, fingerprint):
    """Install and precompile in a new temporary root. Return (python, site) Paths."""
    root, path = Path(root).resolve(), Path(path).resolve()
    env = root / "env"
    python = env / "bin" / "python"
    site = env / "lib" / f"python3.{sys.version_info.minor}" / "site-packages"
    uv = which("uv")
    need(uv and not env.exists(), "uv and fresh root required")
    need(digest(path.read_bytes()) == fingerprint["sha256"], "wheel changed")
    def stage(cmd):
        result = run(cmd, cwd=root, env=environment(root), stdout=DEVNULL, stderr=DEVNULL,
                     stdin=DEVNULL, timeout=120)
        need(result.returncode == 0, "offline environment setup failed")
    stage([sys.executable, "-I", "-B", "-m", "venv", "--without-pip", env])
    stage([uv, "--offline", "--no-config", "--no-cache", "--no-python-downloads",
           "pip", "install", "--no-index", "--no-deps", "--link-mode", "copy",
           "--python", python, path])
    package = site / "speedups"
    check_package(package, fingerprint["sources"])
    extension = site / fingerprint["extension"]
    need(digest(extension.read_bytes()) == fingerprint["extension_sha256"], "installed extension")
    for source in sorted(package.glob("*.py")):
        py_compile.compile(str(source), doraise=True, optimize=0,
                           invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP)
    return python, site
