"""Regenerate the fixed offsets for the seven approved Speedups 0.21.0 archives."""
import argparse
import ast
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import struct
import sys
from zipfile import ZIP_DEFLATED, ZipFile
import zlib

HERE = Path(__file__).resolve().parent
ORIGINAL = "c46ea7dad5b985dc9d9c44449faef2906be1fb097db36e9e9e8c55473823f060"
BEGIN = "# BEGIN VERIFIED OFFSETS"
END = "# END VERIFIED OFFSETS"


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def baseline(path):
    original = path.read_bytes()
    need(sha256(original).hexdigest() == ORIGINAL, "wrong original loader")
    assignments = [n.value for n in ast.parse(original).body if isinstance(n, ast.Assign)
                   and isinstance(n.targets[0], ast.Name) and n.targets[0].id == "SHA256"]
    need(len(assignments) == 1, "missing original wheel pins")
    pins = ast.literal_eval(assignments[0])
    need(len(pins) == 7, "release inventory")
    return pins


def entry(archive, snapshot, name):
    info = archive.getinfo(name)
    start = info.header_offset
    local = struct.unpack_from("<4s5H3I2H", snapshot, start)
    magic, _, flags, method, _, _, crc, length, size, names, extra = local
    start += 30
    need(magic == b"PK\x03\x04" and snapshot[start:start+names] == name.encode("ascii")
         and method == info.compress_type == ZIP_DEFLATED and flags == info.flag_bits == 0
         and crc == info.CRC and length == info.compress_size and size == info.file_size,
         "unsupported or inconsistent ZIP layout")
    offset = start + names + extra
    payload = archive.read(info)
    compressed = snapshot[offset:offset+length]
    stream = zlib.decompressobj(-15)
    need(stream.decompress(compressed, size+1) == payload and len(payload) == size
         and stream.eof and not stream.unused_data and not stream.unconsumed_tail,
         "offset does not reproduce the registered member")
    return offset, length, size, sha256(payload).hexdigest()


def generate(release, original):
    lines = [BEGIN, "RELEASE = {"]
    for name, pin in sorted(baseline(original).items()):
        path = release / name
        need(path.is_file() and not path.is_symlink() and path.stat().st_size <= 200_000,
             "missing or invalid release file")
        snapshot = path.read_bytes()
        need(sha256(snapshot).hexdigest() == pin, "archive differs from original allowlist")
        lines += [f'    "{name}": (', f'        "{pin}", {len(snapshot)}, (']
        if "-py3-none-any" not in name:
            tag = name.split("-")[2][2:]
            with ZipFile(BytesIO(snapshot)) as archive:
                need(len(archive.namelist()) == len(set(archive.namelist())), "duplicate ZIP entry")
                for leaf in ("__init__.py", "first.py", f"_fused.cpython-{tag}-darwin.so"):
                    offset, length, size, digest = entry(archive, snapshot, "speedups/" + leaf)
                    lines.append(f'            ({offset}, {length}, {size}, "{digest}"),')
        lines.append("        )),")
    return "\n".join([*lines, "}", END]) + "\n"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("release", type=Path)
    cli.add_argument("--original", type=Path, default=HERE.parent / "native_from_wheel.py")
    cli.add_argument("--check", type=Path, help="verify this standalone loader without executing it")
    args = cli.parse_args()
    generated = generate(args.release, args.original)
    if args.check:
        text = args.check.read_text(encoding="utf8")
        need(text.count(BEGIN) == text.count(END) == text.count(generated) == 1, "manifest changed")
        print("Verified seven archives and eighteen exact native-wheel members")
    else:
        sys.stdout.write(generated)


if __name__ == "__main__":
    main()
