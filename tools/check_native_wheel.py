"""Check a trusted, optional Speedups arm64 wheel on its exact CPython minor.

Runs native code from the archive. Use --rebuild to compare it to a local
build first, and --install to exercise a fresh offline virtual environment.
"""
import argparse
from base64 import urlsafe_b64encode
import csv
from email.parser import BytesHeaderParser
from hashlib import sha256
from importlib.machinery import EXTENSION_SUFFIXES
from io import BytesIO, StringIO
import os
from pathlib import Path
import platform
import re
import shutil
import stat
from struct import unpack_from
import subprocess
import sys
import sysconfig
from tempfile import TemporaryDirectory
from typing import NamedTuple
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from check_wheel import require, verify_record

PLATFORM = "macosx_11_0_arm64"
LIBSYSTEM = b"/usr/lib/libSystem.B.dylib"
LOCAL_PATHS = re.compile(rb"/(?:Users|home|Library|private|opt|Applications|tmp|var|usr/local)/")
LIMIT = 8 * 1024 * 1024
REQUIRE_API_HELP = ("require the bundled map, stages and engine APIs plus bundled "
                    "ranking from 0.22.0 and column ranking from 0.23.0")


class Target(NamedTuple):
    tag: str
    filename: str

    @property
    def module(self):
        return self.filename.split(".", 1)[0]

    @property
    def source(self):
        return {"_fused": "fused.c", "_rankbuckets": "rankbuckets.c",
                "_frontier": "frontier.c"}[self.module]

    @property
    def member(self):
        return "speedups/" + self.filename

    def images(self, src):
        require(self.module == "_fused", "expected the base interpreter target")
        suffix = self.filename[len("_fused"):]
        images = [self]
        if src.has_rank:
            images.append(self._replace(filename="_rankbuckets" + suffix))
        if src.has_columns:
            images.append(self._replace(filename="_frontier" + suffix))
        return tuple(images)


class Portable(NamedTuple):
    name: str
    version: str
    files: dict

    @property
    def has_rank(self):
        # Determine required images by release version, irrespective of archive contents.
        return tuple(map(int, self.version.split("."))) >= (0, 22, 0)

    @property
    def has_columns(self):
        return tuple(map(int, self.version.split("."))) >= (0, 23, 0)

    @property
    def info(self):
        return self.name + ".dist-info/"

    def wheel(self, tag):
        return f"{self.name}-{tag}.whl"


def host():
    v = sys.version_info
    require(sys.platform == "darwin" and platform.machine() == "arm64" and
            sys.implementation.name == "cpython" and (3, 10) <= v[:2] <= (3, 15) and
            v.releaselevel == "final", "run on native arm64 macOS under CPython 3.10–3.15")
    require(not sys.abiflags and getattr(sys, "_is_gil_enabled", lambda: True)() and
            all(sysconfig.get_config_var(k) in (None, 0, "0") for k in
                ("Py_GIL_DISABLED", "Py_DEBUG", "Py_TRACE_REFS")),
            "requires a regular GIL-enabled, non-debug CPython")
    code = f"{v.major}{v.minor}"
    abi = f"cpython-{code}-darwin"
    suffix = "." + abi + ".so"
    require(sysconfig.get_config_var("SOABI") == abi and
            sysconfig.get_config_var("EXT_SUFFIX") == suffix and suffix in EXTENSION_SUFFIXES,
            "unexpected CPython ABI")
    return Target(f"cp{code}-cp{code}-{PLATFORM}", "_fused" + suffix)


def environment(folder):
    # No inherited compiler options, user startup scripts, package indexes or loader paths.
    return {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "HOME": str(folder),
            "TMPDIR": str(folder), "LC_ALL": "C", "TZ": "UTC", "UV_OFFLINE": "1",
            "UV_NO_CACHE": "1", "UV_NO_CONFIG": "1", "UV_PYTHON_DOWNLOADS": "never"}


def tool(folder, *command):
    result = subprocess.run(command, check=True, cwd=folder, env=environment(folder),
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return result.stdout.strip()


def read_archive(raw):
    require(len(raw) < LIMIT, "oversized wheel")
    with ZipFile(BytesIO(raw)) as z:
        members = z.infolist()
        require(0 < len(members) <= 512 and len(set(z.namelist())) == len(members) and
                sum(m.file_size for m in members) < LIMIT, "duplicate or oversized wheel members")
        files = {}
        for m in members:
            name = m.filename
            require(name == m.orig_filename and re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", name)
                    and not any(part in {".", ".."} for part in name.split("/"))
                    and stat.S_IFMT(m.external_attr >> 16) in (0, stat.S_IFREG)
                    and m.compress_type in (ZIP_DEFLATED, ZIP_STORED) and not (m.flag_bits & 1),
                    "unexpected wheel member type or path")
            files[name] = z.read(m)
            require(not LOCAL_PATHS.search(files[name]), f"local path in {name}")
    return files


def portable(path):
    """Accept this project's ordinary pure wheel with exactly the checkout's Python and C sources."""
    require(path.is_file() and path.stat().st_size < LIMIT, "invalid portable wheel")
    files = read_archive(path.read_bytes())
    project = (ROOT / "pyproject.toml").read_text(encoding="utf-8").split("[project]", 1)[1]
    fields = dict(re.findall(r'(?m)^([\w-]+)\s*=\s*"([^"]+)"\s*$', project.split("\n[", 1)[0]))
    version = fields["version"]
    require(fields["name"] == "speedups-lab" and re.fullmatch(r"\d+\.\d+\.\d+", version),
            "expected speedups-lab release checkout")
    src = Portable("speedups_lab-" + version, version, files)
    require(path.name == src.wheel("py3-none-any"), "portable wheel version or name mismatch")
    names = {src.info + s for s in ("WHEEL", "METADATA", "RECORD", "top_level.txt")}
    expected = {p.relative_to(ROOT).as_posix(): p for p in (ROOT/"speedups").iterdir()
                if p.suffix in (".py", ".c")}
    required = {"speedups/fused.c"}
    if src.has_rank:
        required.update(("speedups/rankbuckets.c", "speedups/order.py"))
    if src.has_columns:
        required.update(("speedups/frontier.c", "speedups/columns.py", "speedups/accelerator.py"))
    require(set(files) == names.union(expected) and required <= expected.keys(),
            "unexpected or missing files in portable wheel")
    verify_record(files, src.info + "RECORD")
    for name, local in expected.items():
        require(local.is_file() and not local.is_symlink() and files[name] == local.read_bytes(),
                f"checkout differs at {name}")
    require(files[src.info+"top_level.txt"] == b"speedups\n", "top-level name")
    wheel = BytesHeaderParser().parsebytes(files[src.info+"WHEEL"])
    require(not wheel.defects and wheel.get_all("Wheel-Version") == ["1.0"] and
            wheel.get_all("Root-Is-Purelib") == ["true"] and wheel.get_all("Tag") == ["py3-none-any"],
            "invalid portable tags")
    body = files[src.info+"METADATA"]
    metadata = BytesHeaderParser().parsebytes(body)
    for key in ("Name", "Version", "Requires-Python"):
        require(not metadata.defects and metadata.get_all(key) == [fields[key.lower()]],
                "invalid portable metadata " + key)
    require(body.partition(b"\n\n")[2].rstrip(b"\n") == (ROOT/"README.md").read_bytes().rstrip(b"\n"),
            "package description differs from checkout")
    return src


def record(files, index, order):
    buf = StringIO(newline="")
    output = csv.writer(buf, lineterminator="\n")
    for name in order:
        data = files[name]
        key = urlsafe_b64encode(sha256(data).digest()).decode("ascii").rstrip("=")
        output.writerow([name, "sha256=" + key, len(data)])
    output.writerow([index, "", ""])
    return buf.getvalue().encode("utf-8")


def pack(src, target, binaries):
    members = {image.member for image in target.images(src)}
    require(set(binaries) == members and not members.intersection(src.files),
            "expected exactly the release's extension files")
    files = dict(src.files)
    files.update(binaries)
    files[src.info+"WHEEL"] = ("Wheel-Version: 1.0\nGenerator: speedups-lab-bundle 1\n"
                               f"Root-Is-Purelib: false\nTag: {target.tag}\n\n").encode("ascii")
    index = src.info + "RECORD"
    order = sorted((n for n in files if n != index), key=lambda n: (n.startswith(src.info), n))
    files[index] = record(files, index, order)
    out = BytesIO()
    with ZipFile(out, "w") as z:
        for name in (*order, index):
            info = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            mode = 0o755 if name in members else 0o644
            info.external_attr = (stat.S_IFREG | mode) << 16
            z.writestr(info, files[name], compress_type=ZIP_DEFLATED, compresslevel=9)
    return out.getvalue()


def inspect_binary(data, target, folder):
    """Parse load commands first. Permit one system library and no path indirections."""
    require(len(data) >= 32, "short extension")
    magic, cpu, subtype, kind, count, length, flags, reserved = unpack_from("<8I", data)
    require((magic, cpu, subtype, kind) == (0xFEEDFACF, 0x0100000C, 0, 8)
            and 0 < count <= 64 and 32 + length <= len(data), "expected a thin arm64 bundle")
    offset = 32
    libraries, versions, uuids, signatures = [], [], [], []
    # Non-path commands for Apple Clang's bundle output. Unknown commands fail closed.
    allowed = {0x19, 0x80000022, 0x2, 0xB, 0x2A, 0x26, 0x29, 0x80000033, 0x80000034}
    for _ in range(count):
        require(offset+8 <= 32+length, "truncated load commands")
        cmd, size = unpack_from("<II", data, offset)
        require(size >= 8 and size % 8 == 0 and offset+size <= 32+length, "load command length")
        part = data[offset:offset+size]
        if cmd == 0x32:  # LC_BUILD_VERSION
            require(size >= 24, "short build version")
            versions.append(unpack_from("<II", part, 8))
        elif cmd == 0xC:  # LC_LOAD_DYLIB
            require(size >= 24, "short dylib command")
            start, = unpack_from("<I", part, 8)
            require(24 <= start < size and b"\0" in part[start:], "bad library name")
            libraries.append(part[start:].split(b"\0", 1)[0])
        elif cmd == 0x1B:  # LC_UUID
            require(size == 24 and any(part[8:]), "invalid UUID")
            uuids.append(part[8:])
        elif cmd == 0x1D:  # LC_CODE_SIGNATURE
            require(size == 16, "invalid signature command")
            start, n = unpack_from("<II", part, 8)
            require(n and start >= 32+length and start+n <= len(data), "signature bounds")
            signatures.append(start)
        else:
            require(cmd in allowed, "unexpected load command")
        offset += size
    require(offset == 32+length and versions == [(1, 11 << 16)] and libraries == [LIBSYSTEM]
            and len(uuids) == len(signatures) == 1, "platform, dependency, UUID or signature mismatch")
    require(not LOCAL_PATHS.search(data) and not re.search(rb"/[-.\w]+/[-.\w]+", data.replace(LIBSYSTEM, b"")),
            "unexpected absolute path in extension")
    file = folder / target.filename
    file.write_bytes(data)
    tool(folder, "/usr/bin/codesign", "--verify", "--strict", file.name)
    signature = tool(folder, "/usr/bin/codesign", "-d", "--verbose=4", file.name).splitlines()
    require("Signature=adhoc" in signature and f"Identifier={file.name}" in signature,
            "unexpected signature or identifier")
    exported = tool(folder, "/usr/bin/nm", "-gUj", file.name)
    require(exported == "_PyInit_" + target.module, "unexpected exported symbols")
    references = tool(folder, "/usr/bin/nm", "-um", file.name).splitlines()
    require(references and all(row.endswith("(from libSystem)") or
                               re.search(r"external _{1,2}Py\w+ \(dynamically looked up\)$", row)
                               for row in references), "unresolved non-Python symbols")


def verify(src, target, raw):
    files = read_archive(raw)
    images = target.images(src)
    require(set(files) == set(src.files) | {image.member for image in images},
            "unexpected native wheel contents")
    verify_record(files, src.info+"RECORD")
    for name, data in src.files.items():
        if name not in (src.info+"WHEEL", src.info+"RECORD"):
            require(files[name] == data, "changed portable content " + name)
    wheel = BytesHeaderParser().parsebytes(files[src.info+"WHEEL"])
    require(not wheel.defects and wheel.get_all("Wheel-Version") == ["1.0"] and
            wheel.get_all("Root-Is-Purelib") == ["false"] and wheel.get_all("Tag") == [target.tag],
            "incorrect platform metadata")
    binaries = {image.member: files[image.member] for image in images}
    require(raw == pack(src, target, binaries), "bundle differs from canonical repack")
    with TemporaryDirectory(prefix="inspect-") as stage:
        for image in images:
            inspect_binary(files[image.member], image, Path(stage))
    return files


# Each public route starts in its own process. The import check must come before
# any packaging, resource, path or type helpers in that process.
SMOKE = r'''
import sys, os
location, stage, version, filename, digest, mode, has_map = sys.argv[1:]
if location == "unpacked":
    sys.path.insert(0, stage)
else:
    assert os.path.realpath(sys.prefix) == os.path.realpath(stage)
sys.setdlopenflags(os.RTLD_NOW | os.RTLD_LOCAL)
assert not any(name == "speedups" or name.startswith("speedups.") for name in sys.modules)
before = set(sys.modules)
import speedups
extensions = {"speedups._fused", "speedups._rankbuckets", "speedups._frontier"}
assert not extensions.intersection(sys.modules)
source_mode = mode in ("columns-portable", "columns-engine-portable")
items = (-3, 5, -3, 5) * 1025
job = ((("x", 4), ("y", 8)), (((), (0, 1, 0)), ((("x", 9),), (0, 1, 0))))
def score(item, read):
    return read("y" if item else "x")
if mode == "map":
    from speedups.first import map_bundled
    assert map_bundled(abs, items) == tuple(map(abs, items))
    assert map_bundled(str.upper, ("é", "a") * 60) == ("É", "A") * 60
elif mode == "stages":
    from speedups.first import map_stages_bundled
    assert map_stages_bundled(items=items, prepare=abs, finish=str) == tuple(map(str, map(abs, items)))
    assert map_stages_bundled(lambda x: x[0], str.upper, ("a/1", "b/2", "a/3")) == ("A", "B", "A")
    try:
        map_stages_bundled(abs, lambda value: next(iter(())), (1,))
    except RuntimeError as exc:
        assert "StopIteration" in str(exc)
    else:
        raise AssertionError("incomplete two-stage response")
elif mode == "engine":
    from speedups.accelerator import Accelerator
    engine = Accelerator.from_bundled()
    assert engine.first_integers(score, int, job, k=2) == ((1, 0), (0, 2))
if mode == "rank":
    from speedups.order import rank_bundled
    assert "speedups._rankbuckets" not in sys.modules, "eager ranking import"
    rows = ([4, "z"], [2, "x"], [1, "o"], [2, "a"], [4, "b"], [2, "a"])
    seen = []
    def secondary(row):
        seen.append(id(row))
        return row[1]
    answer = rank_bundled(rows=rows, primary=lambda r: r[0], secondary=secondary, limit=3)
    expected = (rows[2], rows[3], rows[5])
    assert type(answer) is tuple and len(answer) == len(expected)
    assert all(a is b for a, b in zip(answer, expected)), "incorrect stable ranking"
    assert sorted(seen) == sorted(id(rows[i]) for i in (1, 3, 5)), "unneeded or missing keys"
    def forbidden(row):
        raise AssertionError("ranking invoked a key with zero limit")
    assert rank_bundled(rows, forbidden, forbidden, 0) == ()
    assert "speedups._rankbuckets" in sys.modules, "ranking did not load its extension"
    assert extensions.intersection(sys.modules) == {"speedups._rankbuckets"}, "eager extension"
    added = (set(sys.modules) - before) & {"sysconfig", "subprocess", "setuptools",
                                           "speedups._extensions", "speedups.prebuilt"}
    assert not added, ("unexpected ranking imports", added)
    lib = sys.modules["speedups._rankbuckets"]
    module = "speedups._rankbuckets"
elif mode.startswith("columns"):
    expected_modules = set()
    if mode.startswith("columns-engine"):
        from speedups.accelerator import Accelerator
        if source_mode:
            run = Accelerator().rank_columns
        else:
            run = Accelerator.from_bundled().rank_columns
            expected_modules.add("speedups._fused")
        module = "speedups.accelerator"
    else:
        from speedups.columns import rank_columns, rank_columns_bundled
        run = rank_columns if source_mode else rank_columns_bundled
        module = "speedups.columns"
    assert extensions.intersection(sys.modules) == expected_modules, "eager column import"
    # Four tied rows compete for two places. The third equal label is a
    # distinct but equal record. Returning it would break stable ordering.
    rows = ((2, "z", []), (2, "a", []), (2, "a", []), (2, "a", []),
            (1, "t", [])) + tuple((7, str(i), []) for i in range(11))
    expected = (rows[4], rows[1], rows[2])
    for direct_a, direct_b in ((True, True), (False, True), (True, False), (False, False)):
        first, second = [], []
        def key_a(row):
            first.append(id(row))
            return row[0]
        def key_b(row):
            second.append(id(row))
            return row[1]
        got = run(rows=rows, primary=0 if direct_a else key_a,
                  secondary=1 if direct_b else key_b, limit=3)
        assert type(got) is tuple and len(got) == len(expected)
        assert all(a is b for a, b in zip(got, expected)), "unstable column result"
        assert first == ([] if direct_a else list(map(id, rows)))
        assert sorted(second) == ([] if direct_b else sorted(map(id, rows[:4])))
    def forbidden(row):
        raise AssertionError("unexpected zero-limit callback")
    assert run(rows, forbidden, forbidden, 0) == ()
    assert run(rows, 0, 1, 10**90) == tuple(sorted(rows, key=lambda r: (r[0], r[1])))
    for primary, secondary, error in ((-1, 1, ValueError), (0, True, TypeError), (0, 3, IndexError)):
        try:
            run(rows, primary, secondary)
        except error:
            pass
        else:
            raise AssertionError("accepted invalid column")
    if not source_mode:
        module = "speedups._frontier"
        expected_modules.add(module)
    assert extensions.intersection(sys.modules) == expected_modules, "incorrect column backend"
    added = (set(sys.modules) - before) & {"sysconfig", "subprocess", "setuptools",
                                           "speedups._extensions", "speedups.prebuilt"}
    assert not added, ("unexpected column imports", added)
    lib = sys.modules[module]
else:
    if mode != "core":
        assert "speedups._fused" in sys.modules, "public call did not load the bundled module"
    from speedups import _fused
    assert _fused.first(score, int, 2, job) == ((1, 0), (0, 2))
    assert _fused.first(abs, int, 0, ((), (((), (1, -7, -7)),))) == ((1, 7, 7),)
    plan = _fused.make(abs, int, None, None, 16)
    assert plan.apply((-1, -2, -1), {}) == (1, 2, 1)
    assert plan.fields() is None
    plan.clear()
    if has_map == "yes":
        assert _fused.map_once(abs, items) == tuple(map(abs, items))
    assert extensions.intersection(sys.modules) == {"speedups._fused"}, "map loaded ranking"
    lib, module = _fused, "speedups._fused"
added = (set(sys.modules) - before) & {"typing", "pathlib", "speedups._native_build"}
assert not added, ("unexpected first-use imports", added)
from pathlib import Path
from importlib import metadata, machinery
from hashlib import sha256
import sysconfig
base = Path(stage if location == "unpacked" else sysconfig.get_path("platlib")).resolve()
if location == "installed":
    assert base.is_relative_to(Path(stage).resolve())
    for name in ("speedups", "speedups.accelerator", "speedups.first",
                 "speedups.order", "speedups.columns"):
        if name in sys.modules:
            assert Path(sys.modules[name].__spec__.cached).is_file(), ("missing bytecode", name)
loaded = base / "speedups" / filename
assert Path(speedups.__file__).resolve() == base/"speedups"/"__init__.py"
assert lib.__name__ == module and lib.__spec__.name == module
loader = machinery.SourceFileLoader if source_mode else machinery.ExtensionFileLoader
assert isinstance(lib.__loader__, loader)
assert Path(lib.__file__).resolve() == loaded and sha256(loaded.read_bytes()).hexdigest() == digest
assert metadata.version("speedups-lab") == version
print("Verified", location, mode, version, filename)
'''


def install(directory, wheel):
    env = environment(directory)
    venv = directory / "env"
    subprocess.run([sys.executable, "-I", "-B", "-m", "venv", "--without-pip", str(venv)],
                   cwd=directory, env=env, check=True)
    python = venv / "bin/python"
    uv = shutil.which("uv")
    if uv:
        command = [str(Path(uv).resolve()), "--offline", "--no-config", "--no-cache",
                   "--no-python-downloads", "pip", "install", "--no-index", "--no-deps",
                   "--link-mode", "copy", "--python", str(python), wheel.name]
    else:
        # Only the new venv's bundled ensurepip wheels. No system pip or package index.
        subprocess.run([str(python), "-I", "-B", "-m", "ensurepip", "--default-pip"],
                       cwd=directory, env=env, check=True)
        command = [str(python), "-I", "-B", "-m", "pip", "--isolated", "--disable-pip-version-check",
                   "--no-input", "install", "--no-index", "--no-deps", "--no-cache-dir", wheel.name]
    subprocess.run(command, cwd=directory, env=env, check=True)
    # Prepare installed bytecode in an independent process, without importing speedups.
    prepare = ('import compileall,os,sysconfig; '
               'assert compileall.compile_dir(os.path.join(sysconfig.get_path("platlib"), '
               '"speedups"), force=True, quiet=1)')
    subprocess.run([str(python), "-I", "-B", "-c", prepare], cwd=directory, env=env, check=True)
    return venv, python


def exercise(src, target, files, raw, *, installed=False, require_api=False):
    modes = ["core"]
    if b"def map_bundled(" in files["speedups/first.py"]:
        modes.append("map")
    if b"def map_stages_bundled(" in files["speedups/first.py"]:
        modes.append("stages")
    if b"def from_bundled(" in files["speedups/accelerator.py"]:
        modes.append("engine")
    has_map = bool(re.search(rb'\{\s*"map_once"\s*,', files["speedups/fused.c"]))
    require(not require_api or (len(modes) == 4 and has_map),
            "bundled map, stages and engine APIs required")
    if src.has_rank:
        modes.append("rank")
    if src.has_columns:
        modes.extend(("columns-portable", "columns-engine-portable", "columns", "columns-engine"))
    with TemporaryDirectory(prefix="test-") as temporary:
        directory = Path(temporary)
        if installed:
            wheel = directory / src.wheel(target.tag)
            wheel.write_bytes(raw)
            root, python = install(directory, wheel)
            flags = ["-I", "-B"]
        else:
            root = directory / "unpacked"
            for name, data in files.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
            python, flags = sys.executable, ["-I", "-B", "-S"]
        location = "installed" if installed else "unpacked"
        images = {image.module: image for image in target.images(src)}
        routes = {"rank": "_rankbuckets", "columns": "_frontier", "columns-engine": "_frontier"}
        sources = {"columns-portable": "columns.py", "columns-engine-portable": "accelerator.py"}
        for mode in modes:
            name = sources[mode] if mode in sources else images[routes.get(mode, "_fused")].filename
            key = sha256(files["speedups/" + name]).hexdigest()
            subprocess.run([str(python), *flags, "-", location, str(root), src.version,
                            name, key, mode, "yes" if has_map else "no"],
                           input=SMOKE.encode("utf-8"), cwd=directory,
                           env=environment(directory), check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("portable", type=Path)
    parser.add_argument("native", type=Path)
    parser.add_argument("--sha256", help="expected SHA-256 of the complete native wheel")
    parser.add_argument("--rebuild", action="store_true", help="require matching local compilation")
    parser.add_argument("--install", action="store_true", help="also install offline in a clean venv")
    parser.add_argument("--require-api", action="store_true", help=REQUIRE_API_HELP)
    args = parser.parse_args()
    target, src = host(), portable(args.portable)
    require(args.native.name == src.wheel(target.tag) and args.native.stat().st_size < LIMIT,
            "incorrect platform wheel filename or size")
    raw = args.native.read_bytes()
    key = sha256(raw).hexdigest()
    require(args.sha256 is None or key == args.sha256.lower(), "native wheel checksum mismatch")
    files = verify(src, target, raw)
    if args.rebuild:
        from build_native_wheel import compile_extension
        for image in target.images(src):
            require(compile_extension(src, image) == files[image.member],
                    "rebuilt binary differs for " + image.filename)
    exercise(src, target, files, raw, require_api=args.require_api)
    if args.install:
        exercise(src, target, files, raw, installed=True, require_api=args.require_api)
    print(key, args.native.name)


if __name__ == "__main__":
    main()
