"""Run with python3 -I -B -S first_from_wheel.py PATH_TO_TRUSTED_PORTABLE_WHEEL."""
import sys

sys.dont_write_bytecode = True
from hashlib import sha256
import os
from zipimport import zipimporter

WHEEL = "speedups_lab-0.21.0-py3-none-any.whl"
SIZE = 165720
DIGEST = "ef7c85a3d6c196252608e3f56304a1bd568a17a106605e06528bdb75ad72550e"


def load_stages(path, *, ordinary=False):
    """Use only an unchanged, trusted local file in a fresh single-threaded process."""
    archive = os.path.abspath(path)
    package = os.path.join(archive, "speedups")
    if "speedups" in sys.modules or "speedups.first" in sys.modules:
        raise RuntimeError("start a fresh interpreter with -I -B -S")
    if not os.path.isfile(archive):
        raise ValueError("expected a regular local wheel file")
    with open(archive, "rb") as source:
        raw = source.read(SIZE + 1)
    if len(raw) != SIZE or sha256(raw).hexdigest() != DIGEST:
        raise ValueError("expected the SHA-256 of " + WHEEL)
    del raw

    paths = (archive, package)
    if any(name in sys.path_importer_cache for name in paths):
        raise RuntimeError("start a fresh interpreter without this wheel on the search path")
    try:
        if not ordinary and sys.implementation.name == "cpython" and (3, 10) <= sys.version_info < (3, 15):
            # These releases can compile a module just to discover its filename.
            # Both names are fixed by the wheel's digest. Use the normal loader
            # for all source code, execution and any other filename request.
            class Pinned(zipimporter):
                def get_filename(self, fullname):
                    if fullname == "speedups":
                        return os.path.join(package, "__init__.py")
                    if fullname == "speedups.first":
                        return os.path.join(package, "first.py")
                    return super().get_filename(fullname)

            for name in paths:
                sys.path_importer_cache[name] = Pinned(name)
        sys.path.insert(0, archive)
        try:
            from speedups.first import map_stages
        finally:
            sys.path.pop(0)
    finally:
        for name in paths:
            sys.path_importer_cache.pop(name, None)

    for name in ("speedups", "speedups.first"):
        loader = sys.modules[name].__loader__
        if not isinstance(loader, zipimporter) or loader.archive != archive:
            raise ImportError("unexpected module origin for " + name)
    return map_stages


def normalize(row):
    return " ".join(row.partition("|")[2].casefold().split())


def describe(map_stages, rows):
    calls = 0

    def finish(label):
        nonlocal calls
        calls += 1  # For display only. The answer depends solely on the label.
        return label.title()

    return map_stages(normalize, finish, rows), calls


def main(path):
    map_stages = load_stages(path)
    shared = ("101|sea salt", "102|Green Tea", "103| SEA   SALT",
              "104|green tea ", "105| Sea Salt", "106|GREEN TEA")
    unique = ("201|sea salt", "202|Green Tea", "203|Oat Milk",
              "204|rye bread", "205|olive oil", "206|Dark Roast")
    for name, rows in (("Shared labels", shared), ("Unique labels", unique)):
        answers, calls = describe(map_stages, rows)
        print(name, len(rows), "rows,", calls, "finish calls")
        print(" / ".join(answers))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python3 -I -B -S first_from_wheel.py " + WHEEL)
    try:
        main(sys.argv[1])
    except (OSError, ImportError, RuntimeError, ValueError) as exc:
        raise SystemExit(str(exc)) from exc
