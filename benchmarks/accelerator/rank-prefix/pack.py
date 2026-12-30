"""Build the independent Speedups Prefix wheel for a regular macOS arm64 CPython."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "tools"))
import check_native_wheel as native
from check_wheel import require, verify_record

VERSION = "1.0.0"
STEM = "speedups_prefix-" + VERSION
DIST = STEM + ".dist-info/"
INDEX = DIST + "RECORD"
API = b'''"""Stable partial ranking of in-memory records."""
from ._fanout import rank

__all__ = ["rank"]
__version__ = "1.0.0"
'''


def target():
    abi = native.host()
    return native.Target(abi.tag, abi.filename.replace("_fused", "_fanout"))


def payload(t, image):
    files = {
        "speedups_prefix/__init__.py": API,
        "speedups_prefix/" + t.filename: image,
        "speedups_prefix/fanout.c": (HERE / "fanout.c").read_bytes(),
        DIST + "METADATA": (
            "Metadata-Version: 2.1\nName: speedups-prefix\n"
            f"Version: {VERSION}\n"
            "Summary: Stable partial ranking by two fields or pure functions\n"
            "Requires-Python: >=3.10,<3.16\n"
            "Project-URL: Source, https://github.com/hugolikesC/speedups\n\n"
        ).encode(),
        DIST + "WHEEL": ("Wheel-Version: 1.0\nGenerator: speedups-prefix\n"
                         f"Root-Is-Purelib: false\nTag: {t.tag}\n").encode(),
    }
    files[INDEX] = native.record(files, INDEX, sorted(files))
    return files


def archive(t, image):
    buf = BytesIO()
    with ZipFile(buf, "w") as z:
        for name, content in payload(t, image).items():
            entry = ZipInfo(name, (2026, 12, 30, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            z.writestr(entry, content, compress_type=ZIP_DEFLATED, compresslevel=9)
    return buf.getvalue()


def inspect(t, raw, registered=False):
    data = native.read_archive(raw)
    key = "speedups_prefix/" + t.filename
    require(key in data and INDEX in data, "missing extension or index")
    verify_record(data, INDEX)
    image = data[key]
    require(data == payload(t, image), "unexpected contents or sources")
    with TemporaryDirectory() as folder:
        native.inspect_binary(image, t, Path(folder))
    if registered:
        v = str(sys.version_info.major) + str(sys.version_info.minor)
        require(v in ("313", "315"), "no registered timing for this interpreter")
        stamp = json.loads((HERE / f"modules{v}.json").read_bytes())
        require(stamp["prototype"] == sha256(image).hexdigest(), "binary differs from timed image")
        require(stamp["source"] == sha256(data["speedups_prefix/fanout.c"]).hexdigest(),
                "source differs from registration")
    return image


def compile_one(t):
    with TemporaryDirectory() as folder:
        tmp = Path(folder)
        env = native.environment(tmp)
        env["SDKROOT"] = native.tool(tmp, "/usr/bin/xcrun", "--sdk", "macosx", "--show-sdk-path")
        env["MACOSX_DEPLOYMENT_TARGET"] = "11.0"
        subprocess.run([sys.executable, "-IBS", HERE / "build.py", "--out", tmp],
                       cwd=tmp, env=env, stdout=subprocess.PIPE, check=True)
        return archive(t, (tmp / t.filename).read_bytes())


def main():
    p = ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--out", type=Path, help="new wheel in this directory")
    group.add_argument("--check", type=Path, help="inspect the wheel without importing it")
    p.add_argument("--registered", action="store_true", help="require a timed 3.13 or 3.15 image")
    opt = p.parse_args()
    t = target()
    name = f"{STEM}-{t.tag}.whl"
    if opt.out:
        path = opt.out / name
        require(not path.exists() and not path.is_symlink(), "choose an unused target")
        raw = compile_one(t)
        require(raw == compile_one(t), "independent builds differ")
        inspect(t, raw, opt.registered)
        opt.out.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as f:
            f.write(raw)
        require(path.read_bytes() == raw, "wheel write failed")
    else:
        path = opt.check
        require(path.name == name and path.is_file() and not path.is_symlink(),
                "wrong wheel name or file type")
        raw = path.read_bytes()
        inspect(t, raw, opt.registered)
    print(sha256(raw).hexdigest(), name)


if __name__ == "__main__":
    main()
