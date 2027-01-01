"""Compare a source file or wheel with the corrected dispatcher, without loading it."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ORIGINAL = HERE.parents[1] / "release043" / "loops.py"
EXPECTED = "be0fed349920d3dec7b7d0ea2b7f6a343a9344e5c3d74ecf58e1e350b9e5011f"


def reference():
    before = ORIGINAL.read_bytes()
    old = b"if args is not None and _short(function, args, kwargs):"
    new = (b"if args is not None and (_short(function, args, kwargs) or "
           b"_small_count(function, args, kwargs)):")
    if before.count(old) != 1:
        raise ValueError("unexpected baseline")
    trial = before.replace(old, new) + b"\n\n" + (HERE / "count.py").read_bytes()
    if sha256(trial).hexdigest() != EXPECTED:
        raise ValueError("trial source differs from the recorded correction")
    return trial


def compare(path, trial):
    if path.suffix == ".whl":
        with ZipFile(path) as z:
            names = [x for x in z.infolist() if x.filename == "speedups/loops.py"]
            if len(names) != 1 or names[0].file_size != len(trial):
                raise ValueError(f"missing, duplicate or wrong length in {path}")
            data = z.read(names[0])
    else:
        data = path.read_bytes()
    if data != trial:
        raise ValueError(f"dispatcher differs in {path}")
    print("Matched", path.name, EXPECTED)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("files", type=Path, nargs="+")
    args = parser.parse_args()
    trial = reference()
    for path in args.files:
        compare(path, trial)
