"""Collect dependency notices from a locked release build and its toolchain."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from shutil import copyfile
from subprocess import check_output


def collect(metadata, output, docs):
    cargo = json.loads(metadata.read_bytes())
    if output.exists():
        raise FileExistsError(output)
    output.mkdir(parents=True)
    versions = cargo["packages"]
    codegen = next(p for p in versions if p["name"] == "cranelift-codegen")
    default = Path(codegen["manifest_path"]).parent/"LICENSE"
    assert b"LLVM" in default.read_bytes()
    index = ["StepFast and StepRun dependency notices", "",
             "This inventory includes build dependencies from the Cargo platform graph.",
             "An asterisk marks a crate with the same Apache-2.0 WITH LLVM-exception",
             "declaration and no separate top-level license file. Its directory contains",
             "the corresponding license text from cranelift-codegen.", "",
             "name  version  declaration  directory"]
    for p in sorted(versions, key=lambda item: (item["name"], item["version"])):
        if p["name"] in ("stepfast", "steprun"):
            continue
        assert p["source"] and p["license"]
        name = p["name"] + "-" + p["version"]
        root = Path(p["manifest_path"]).parent
        files = [f for f in root.iterdir() if f.is_file()
                 and f.name.lower().startswith(("licen", "notice", "copyright"))]
        mark = ""
        if not files:
            assert p["license"] == "Apache-2.0 WITH LLVM-exception"
            files, mark = [default], " *"
        directory = output / "crates" / name
        directory.mkdir(parents=True)
        for f in files:
            copyfile(f, directory/f.name)
        index.append(f"{p['name']}  {p['version']}  {p['license']}  crates/{name}{mark}")
    info = output/"rust"
    info.mkdir()
    for f in sorted((docs/"licenses").glob("*.txt")):
        copyfile(f, info/f.name)
    for name in ("Apache-2.0.txt", "MIT.txt", "LLVM-exception.txt"):
        assert (info/name).is_file()
    copyfile(docs/"COPYRIGHT-library.html", info/"COPYRIGHT-library.html")
    index.extend(("", check_output(["rustc", "--version"], text=True).strip(),
                  "See rust/COPYRIGHT-library.html and rust/*.txt for the Rust library."))
    (output/"THIRD-PARTY.txt").write_text("\n".join(index)+"\n", encoding="utf-8")
    hashes = [f"{sha256(f.read_bytes()).hexdigest()}  {f.relative_to(output).as_posix()}\n"
              for f in sorted(output.rglob("*")) if f.is_file()]
    (output/"SHA256SUMS").write_text("".join(hashes), encoding="utf-8")
    print(len(versions)-1, "dependency entries and", len(hashes), "notice files")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("metadata", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--docs", type=Path)
    opt = parser.parse_args()
    if opt.docs is None:
        sysroot = check_output(["rustc", "--print", "sysroot"], text=True).strip()
        opt.docs = Path(sysroot)/"share/doc/rust"
    collect(opt.metadata, opt.destination, opt.docs)
