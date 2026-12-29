"""Check a trusted speedups-headings wheel locally, without importing the extension."""
import argparse
from base64 import urlsafe_b64encode
from hashlib import sha256
from importlib.machinery import EXTENSION_SUFFIXES
from io import BytesIO
from pathlib import Path
import platform
import re
import stat
import subprocess
import sys
import sysconfig
from tempfile import TemporaryDirectory
from typing import NamedTuple
from zipfile import ZIP_STORED, ZipFile, ZipInfo


DIST = "speedups_headings-1.0.0"
INFO = DIST + ".dist-info/"
LIMIT = 1 << 20
SYSTEM = "/usr/lib/libSystem.B.dylib"


class Target(NamedTuple):
    module: str
    tag: str

    @property
    def wheel(self):
        return f"{DIST}-{self.tag}.whl"


def require(value, message):
    if not value:
        raise SystemExit(message)


def host():
    v = sys.version_info
    require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode, "use python -IBS")
    require(sys.platform == "darwin" and platform.machine() == "arm64" and
            sys.implementation.name == "cpython" and (3, 10) <= v[:2] <= (3, 15) and
            v.releaselevel == "final", "requires Apple silicon macOS and CPython 3.10 through 3.15")
    require(not sys.abiflags and getattr(sys, "_is_gil_enabled", lambda: True)() and
            all(sysconfig.get_config_var(k) in (None, 0, "0") for k in
                ("Py_GIL_DISABLED", "Py_DEBUG", "Py_TRACE_REFS")), "requires regular GIL CPython")
    version = f"{v.major}{v.minor}"
    abi = f"cpython-{version}-darwin"
    suffix = "." + abi + ".so"
    require(sysconfig.get_config_var("SOABI") == abi and
            sysconfig.get_config_var("EXT_SUFFIX") == suffix and suffix in EXTENSION_SUFFIXES,
            "unexpected CPython ABI")
    return Target("_fastheadings" + suffix, f"cp{version}-cp{version}-macosx_11_0_arm64")


def environment(root):
    return {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "LC_ALL": "C",
            "HOME": str(root), "TMPDIR": str(root)}


def tool(root, *command):
    run = subprocess.run(command, cwd=root, env=environment(root), check=True, text=True,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return run.stdout.strip()


def pack(target, binary):
    files = {
        target.module: binary,
        INFO + "METADATA": (
            b"Metadata-Version: 2.1\nName: speedups-headings\nVersion: 1.0.0\n"
            b"Summary: Scan heading lines in plain Python strings\nRequires-Python: >=3.10,<3.16\n\n"
        ),
        INFO + "WHEEL": (
            "Wheel-Version: 1.0\nGenerator: speedups-headings 1\n"
            f"Root-Is-Purelib: false\nTag: {target.tag}\n\n"
        ).encode("ascii"),
    }
    rows = []
    for name, data in files.items():
        digest = urlsafe_b64encode(sha256(data).digest()).decode("ascii").rstrip("=")
        rows.append(f"{name},sha256={digest},{len(data)}\n")
    record = INFO + "RECORD"
    files[record] = ("".join(rows) + record + ",,\n").encode("ascii")
    buf = BytesIO()
    with ZipFile(buf, "w") as z:
        for name, data in files.items():
            info = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            mode = 0o755 if name == target.module else 0o644
            info.external_attr = (stat.S_IFREG | mode) << 16
            z.writestr(info, data, compress_type=ZIP_STORED)
    return buf.getvalue()


def inspect_binary(target, binary):
    require(not re.search(rb"/[-.\w]+/[-.\w]+", binary.replace(SYSTEM.encode("ascii"), b"")),
            "unexpected absolute path in extension")
    with TemporaryDirectory() as folder:
        root = Path(folder)
        name = target.module
        (root / name).write_bytes(binary)
        header = tool(root, "/usr/bin/otool", "-hv", name).splitlines()[-1].split()
        require(header[:5] == ["MH_MAGIC_64", "ARM64", "ALL", "0x00", "BUNDLE"] and
                tool(root, "/usr/bin/lipo", "-archs", name) == "arm64", "expected a thin arm64 bundle")
        loads = tool(root, "/usr/bin/otool", "-l", name)
        commands = re.findall(r"^\s*cmd (\S+)", loads, re.M)
        allowed = {"LC_SEGMENT_64", "LC_DYLD_INFO_ONLY", "LC_SYMTAB", "LC_DYSYMTAB", "LC_UUID",
                   "LC_BUILD_VERSION", "LC_SOURCE_VERSION", "LC_LOAD_DYLIB", "LC_FUNCTION_STARTS",
                   "LC_DATA_IN_CODE", "LC_CODE_SIGNATURE", "LC_DYLD_EXPORTS_TRIE", "LC_DYLD_CHAINED_FIXUPS"}
        require(set(commands) <= allowed and len(commands) == int(header[5]) and
                all(commands.count(k) == 1 for k in ("LC_LOAD_DYLIB", "LC_BUILD_VERSION",
                                                    "LC_CODE_SIGNATURE", "LC_UUID")) and
                re.findall(r"^\s*name (\S+)", loads, re.M) == [SYSTEM], "unexpected load commands")
        require(re.findall(r"^\s*platform (\S+)", loads, re.M) in (["1"], ["MACOS"]) and
                re.findall(r"^\s*minos (\S+)", loads, re.M) == ["11.0"], "expected macOS 11.0 target")
        tool(root, "/usr/bin/codesign", "--verify", "--strict", name)
        signature = tool(root, "/usr/bin/codesign", "-dvv", name).splitlines()
        require("Signature=adhoc" in signature and "Identifier=" + name in signature,
                "wrong ad-hoc signature or extension identifier")
        require(tool(root, "/usr/bin/nm", "-gUj", name) == "_PyInit__fastheadings", "unexpected exports")
        imports = tool(root, "/usr/bin/nm", "-um", name).splitlines()
        require(imports and all(line.endswith("(from libSystem)") or
                                re.search(r"external _{1,2}Py\w+ \(dynamically looked up\)$", line)
                                for line in imports), "unexpected symbol dependencies")


def read_file(path):
    require(not path.is_symlink() and path.is_file() and 0 < path.stat().st_size < LIMIT,
            "expected a regular local file under 1 MiB")
    return path.read_bytes()


def verify(target, raw):
    require(0 < len(raw) < LIMIT, "unexpected wheel size")
    with ZipFile(BytesIO(raw)) as z:
        names = [target.module, INFO + "METADATA", INFO + "WHEEL", INFO + "RECORD"]
        require(z.namelist() == names and all(m.compress_type == ZIP_STORED and
                m.file_size == m.compress_size < LIMIT for m in z.infolist()),
                "unexpected, duplicate or missing wheel members")
        binary = z.read(target.module)
    # Canonical reconstruction checks every byte including RECORD, permissions and headers.
    require(pack(target, binary) == raw, "wheel differs from its canonical archive")
    inspect_binary(target, binary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheel", type=Path)
    parser.add_argument("--sha256", help="expected digest from a trusted source")
    args = parser.parse_args()
    target = host()
    require(args.wheel.name == target.wheel, "wrong filename, interpreter or platform")
    raw = read_file(args.wheel)
    digest = sha256(raw).hexdigest()
    require(args.sha256 is None or args.sha256 == digest, "wheel SHA-256 mismatch")
    verify(target, raw)
    print(digest, args.wheel.name)


if __name__ == "__main__":
    main()
