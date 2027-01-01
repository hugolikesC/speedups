"""Bundle the two fixed compiler files into one macOS command."""
import argparse
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory


def build(dest):
    root = Path(__file__).resolve().parent
    src = ("(function(){\n'use strict';\n" + (root/"reader.js").read_text(encoding="utf-8")
           + "\n" + (root/"engine.js").read_text(encoding="utf-8")
           + "\nreturn solveRuleFile;\n})()\n").encode("utf-8")
    if not src or b"\0" in src:
        raise ValueError("invalid compiler source")
    with TemporaryDirectory() as work:
        header = Path(work)/"compiler.inc"
        body = "".join(",".join(str(n) for n in src[i:i+24])+",\n" for i in range(0,len(src),24))
        header.write_text("static const unsigned char compiler_js[] = {\n"+body+"0};\n", encoding="ascii")
        binary = Path(work)/"stepfile"
        run(["cc", "-O2", "-std=c11", "-Wall", "-Wextra", "-Werror", "-I"+work,
             str(root/"main.c"), "-framework", "JavaScriptCore", "-o", binary], check=True)
        with dest.open("xb") as out:
            out.write(binary.read_bytes())
        dest.chmod(0o755)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new file for the executable")
    build(parser.parse_args().output)
