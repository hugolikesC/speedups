"""Build sortfile with this CPython's complete Unicode folding table."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unicodedata


def folding():
    # Zero means unchanged. Only allocate pages containing a non-ASCII mapping.
    pages = [0] * 0x1100
    entries = [[0] * 256]
    data = bytearray()
    for point in range(128, 0x110000):
        if 0xD800 <= point <= 0xDFFF:
            continue
        char = chr(point)
        folded = char.casefold()
        if folded == char:
            continue
        encoded = folded.encode()
        if not 0 < len(encoded) < 256 or len(data) >= 1 << 24:
            raise ValueError("case-folding entry too large")
        page, offset = divmod(point, 256)
        if not pages[page]:
            pages[page] = len(entries)
            entries.append([0] * 256)
        entries[pages[page]][offset] = (len(data) << 8) | len(encoded)
        data.extend(encoded)
    return (f"pub static PAGES: [u8; {len(pages)}] = {pages};\n"
            f"pub static ENTRIES: [[u32; 256]; {len(entries)}] = {entries};\n"
            f"pub static DATA: [u8; {len(data)}] = {list(data)};\n").encode("ascii")


def build(folder):
    rustc = shutil.which("rustc")
    if rustc is None:
        raise SystemExit("Install a Rust toolchain with rustc in PATH")
    folder.mkdir(parents=True, exist_ok=True)
    output = folder / "sortfile"
    if output.exists() or output.is_symlink():
        raise SystemExit("Choose an output directory without an existing sortfile")
    table = folding()
    with TemporaryDirectory(dir=folder.resolve(), prefix="compile-") as tmp:
        place = Path(tmp)
        (place / "fold.rs").write_bytes(table)
        (place / "sortfile.rs").write_bytes(Path(__file__).with_name("sortfile.rs").read_bytes())
        env = {k: os.environ[k] for k in ("HOME", "PATH", "RUSTUP_HOME", "RUSTUP_TOOLCHAIN")
               if k in os.environ}
        env.update(RUSTUP_AUTO_INSTALL="0", LC_ALL="C", TZ="UTC", TMPDIR=tmp)
        flags = ["--edition=2021", "-O", "-Dwarnings", "-Ccodegen-units=1",
                 "-Cpanic=abort", "-Cstrip=symbols", "--remap-path-prefix", tmp + "=."]
        if sys.platform == "darwin":
            env["MACOSX_DEPLOYMENT_TARGET"] = "13.0"
            flags.append("-Clink-arg=-Wl,-adhoc_codesign")
        subprocess.run([rustc, "--version"], cwd=place, env=env, check=True)
        subprocess.run([rustc, *flags, "sortfile.rs", "-o", "sortfile"],
                       cwd=place, env=env, check=True)
        if sys.platform == "darwin":
            subprocess.run(["/usr/bin/codesign", "--verify", "--strict", "sortfile"],
                           cwd=place, env=env, check=True)
        data = (place / "sortfile").read_bytes()
        if any(path in data for path in (b"/" + b"Users/", b"/" + b"home/", b"/" + b"private/", os.fsencode(tmp))):
            raise ValueError("unexpected local path in executable")
        with output.open("xb") as f:
            f.write(data)
        output.chmod(0o755)
    print(f"Python {sys.version.split()[0]} Unicode {unicodedata.unidata_version}")
    print(sha256(table).hexdigest(), "fold.rs")
    print(sha256(data).hexdigest(), "sortfile")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    build(parser.parse_args().out)
