"""Verify a trusted local speedups-lab wheel against this checkout, offline."""
import argparse
from base64 import urlsafe_b64encode
import csv
from email.parser import BytesHeaderParser
from hashlib import sha256
from importlib import import_module, metadata, resources
from io import StringIO
from operator import mul
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from zipimport import zipimporter


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def verify_record(files, record):
    seen = set()
    for path, digest, size in csv.reader(StringIO(files[record].decode("utf-8"), newline=""),
                                         strict=True):
        require(path in files and path not in seen, f"unexpected RECORD entry {path}")
        seen.add(path)
        if path == record:
            require(not digest and not size, "RECORD must omit its own digest and size")
            continue
        raw = files[path]
        encoded = urlsafe_b64encode(sha256(raw).digest()).rstrip(b"=").decode("ascii")
        require(digest == "sha256=" + encoded and size == str(len(raw)), f"bad RECORD for {path}")
    require(seen == files.keys(), f"missing RECORD entries {sorted(files.keys() - seen)}")


def verify_archive(wheel, root):
    # This project's static, one-line project fields also work on Python 3.10.
    text = (root / "pyproject.toml").read_text(encoding="utf-8")
    project = text.split("[project]", 1)[1].split("\n[", 1)[0]
    fields = dict(re.findall(r'''(?m)^([\w-]+)\s*=\s*["']([^"']+)["']''', project))
    require(fields["name"] == "speedups-lab", "unexpected checkout")
    version = fields["version"]
    stem = f"speedups_lab-{version}"
    info = stem + ".dist-info/"
    with ZipFile(wheel) as archive:
        require(len(archive.namelist()) == len(set(archive.namelist())), "duplicate ZIP member")
        files = {i.filename: archive.read(i) for i in archive.infolist() if not i.is_dir()}
    required = {info + f for f in ("RECORD", "WHEEL", "METADATA")}
    require(required <= files.keys(), f"missing metadata {sorted(required - files.keys())}")
    verify_record(files, info + "RECORD")
    headers = BytesHeaderParser()
    package = headers.parsebytes(files[info + "METADATA"])
    for key in ("Name", "Version", "Requires-Python"):
        require(package.get_all(key) == [fields[key.lower()]], f"wrong METADATA {key}")
    tags = headers.parsebytes(files[info + "WHEEL"])
    require(tags.get_all("Root-Is-Purelib") == ["true"] and tags.get_all("Tag") == ["py3-none-any"],
            "expected a pure Python wheel")
    require(wheel.name == stem + "-py3-none-any.whl", "wheel filename disagrees with metadata")

    src = root / "speedups"
    paths = [*src.rglob("*.py"), src / "pair.c"]
    for source in ("rows.c", "queries.c", "objects.c", "top.c", "diff.c", "fused.c", "editops.c", "rankbuckets.c", "frontier.c"):
        if (src / source).is_file():
            paths.append(src / source)
    wanted = {p.relative_to(root).as_posix(): p for p in paths}
    actual = {p for p in files if not p.startswith(info)}
    require(actual == wanted.keys(), f"package file differences {sorted(actual ^ wanted.keys())}")
    for name, path in wanted.items():
        require(files[name] == path.read_bytes(), f"checkout differs at {name}")
    print(f"Verified {len(files)} RECORD entries and {len(wanted)} package files.", flush=True)
    return version


def build_pair(source):
    if sys.platform == "darwin":
        if not os.environ.get("SDKROOT"):
            sdk = subprocess.check_output(["xcrun", "--show-sdk-path"], text=True)
            os.environ["SDKROOT"] = sdk.strip()  # Only the isolated native test process.
        flags, output = ["-arch", platform.machine(), "-dynamiclib"], "pair.dylib"
    elif sys.platform.startswith("linux"):
        flags, output = ["-shared"], "pair.so"
    else:
        raise ValueError("--native supports macOS and Linux")
    Path("pair.c").write_bytes(source)
    subprocess.run(["cc", "-O3", "-std=c11", "-fPIC", *flags, "pair.c", "-o", output],
                   check=True)
    return Path(output).resolve()


def pairs(cls, library=None):
    data = bytes(range(256)) * 256 + b"\0\n\n,,\n"
    path = Path("bytes.bin")
    path.write_bytes(data)
    for a, b in ((44, 10), (0, 255), (10, 10)):
        counter = cls(a, b, library)
        valid = ("builtin",) if library is None else ("neon", "portable")
        require(counter.backend in valid, "BytePair backend")
        for n in (0, 2047, 2048, 16321, len(data)):
            expected = data.count(a, 0, n), data.count(b, 0, n)
            require(counter.count(data, n) == counter.count(bytearray(data), n) == expected,
                    "BytePair buffer")
        totals = data.count(a), data.count(b)
        require(counter.count_file(path, block_size=4096) == totals, "BytePair file")
    print("BytePair passed using", counter.backend)


def smoke(wheel, version, native):
    # Run only in a fresh isolated interpreter in the temporary directory.
    sys.path.insert(0, wheel)
    with ZipFile(wheel) as archive:
        for member in archive.namelist():
            if member.startswith("speedups/") and member.endswith(".py"):
                module = member[:-3].replace("/", ".").removesuffix(".__init__")
                loader = import_module(module).__loader__
                require(isinstance(loader, zipimporter) and loader.archive == wheel, module)
        bundled = resources.files("speedups")
        source = bundled.joinpath("pair.c").read_bytes()
        require(source == archive.read("speedups/pair.c"), "wrong pair.c resource")
        for name in ("top.c", "diff.c", "fused.c", "editops.c", "rankbuckets.c", "frontier.c"):
            require(bundled.joinpath(name).read_bytes() == archive.read("speedups/" + name),
                    f"wrong {name} resource")
        fast = "speedups/fastrows.py" in archive.namelist()
        queries = "speedups/fastqueries.py" in archive.namelist()
        objects = "speedups/fastobjects.py" in archive.namelist()
        if objects:
            body = bundled.joinpath("objects.c").read_bytes()
            require(body == archive.read("speedups/objects.c"), "wrong objects.c resource")
        if queries:
            contents = bundled.joinpath("queries.c").read_bytes()
            require(contents == archive.read("speedups/queries.c"), "wrong queries.c resource")
        if fast:
            rows = bundled.joinpath("rows.c").read_bytes()
            require(rows == archive.read("speedups/rows.c"), "wrong rows.c resource")
    require(metadata.version("speedups-lab") == version, "wrong imported distribution")

    import speedups as s
    from speedups.batched import map_batches
    from speedups.validated import map_edits
    from speedups.ranking import TopK
    from speedups.revisions import SnapshotReducer
    from speedups.pathindex import PathIndex
    from speedups.guarded import compile_guarded
    from speedups.words import WordRanking
    from speedups.accelerator import Accelerator

    engine = Accelerator(verify=True)
    leaders = engine.watch(lambda key, read: read(key),
                           {"oak": 91, "pine": 60, "maple": 72}).then(lambda x: x // 10).top(2)
    orders = ("oak", "pine", "maple") * 2
    require(leaders(orders) == (0, 3) and leaders(orders, {"maple": 132}) == (2, 5)
            and leaders.stats.evaluations == 1, "accelerated ranking")
    from speedups.__main__ import demo, first, plan
    from speedups.first import map_once, map_stages
    values = (-3, 5, -7) * 100
    require(map_once(abs, values) == tuple(map(abs, values)), "first map")
    require(map_stages(abs, str, values) == tuple(map(str, map(abs, values))), "two-stage map")
    require(first()["positions"] == (1, 5, 9), "first report")
    job = ((), (((), values),))
    require(engine.first_integers(abs, int, job, k=2) == ((2, 5),), "first integers")
    stream = engine.map(abs).streams(baseline=lambda job: tuple(tuple(map(abs, xs)) for xs in job))
    require(stream.first((values,)) == (tuple(map(abs, values)),), "first stream")
    try:
        Accelerator.from_bundled()
    except ImportError as error:
        require("native speedups-lab wheel" in str(error), "missing native wheel guidance")
    else:
        raise AssertionError("unexpected extension in portable wheel")
    require(plan(engine)["reports"][-1]["last"] == {"first": 15, "second": 47},
            "automatic stream plan")
    require(demo(engine)["frames"][-1]["evaluations"] == 0, "package demo")
    lookup = engine.map(lambda x: x % 2).top(2).table(4)
    require(lookup((0, 3, 1)) == (1, 2), "rank after lookup")
    clean = engine.map(lambda code: code if code else None).bytes()
    selected = engine.tune(lambda job: job.replace(b"\x00", b""), {"clean": clean},
                           (b"", b"a\x00b", b"c" * 2048))
    require(selected(b"d\x00e") == b"de" and clean(b"q\x00") == b"q", "tuning and bytes")
    restored = engine.restore(lambda job: job.replace(b"\x00", b""), {"clean": clean},
                              selected.profile("wheel-1"), revision="wheel-1")
    require(restored.decisions == selected.decisions and restored.timings == ()
            and restored(b"\x00q") == b"q", "restored choice")
    fold = engine.edits(abs, lambda a, b: a + b, 0)
    require(fold.apply((2, -3, 6)) == 11 and fold.edit(1, 2, (5,)) == 13, "ordered splices")
    scores = engine.integers(abs, lambda x: x // 10)
    require(scores.apply((17, 32, -17)) == (1, 3, 1), "portable integer pipeline")
    hits = engine.search(r"\bfox(\d)").apply(("fox2", "fox2"))
    require(hits[0] == hits[1] and hits[0][0].values == ("fox2", "2"), "accelerated search")
    scan = engine.scan((bytes(256),), (tuple(int(i == 10) for i in range(256)),))
    require(scan.apply(b"a\nb\n") == (0, 2) and scan.edit(0, 2, b"") == (0, 1), "scan")
    documents = engine.documents(len, lambda a, b: a + b).then(lambda n: n // 3)
    require(documents.apply(b"abcdef") == 2, "document reduction")
    ranking = TopK((4, 5, 5, 0), 2)
    old = ranking.apply(())
    require(ranking.apply(((0, 6),)) == (0, 1) and old == (1, 2), "top k updates")
    revisions = SnapshotReducer(lambda b: b.count(b"a"), lambda x, y: x + y)
    require(revisions.apply(b"aaa") == 3 and revisions.apply(b"aaabaaa") == 6, "snapshots")
    words = WordRanking.from_first(b"from with and with", 2)
    require(words.vocabulary == (b"and", b"from", b"with")
            and words.apply(b"from with and with") == (2, 0)
            and words.apply(b"from from and") == (1, 0), "word ranking")
    pattern = compile_guarded("](", "!", r"([^#()\s]*)(?:#[^)]*)?\)")
    require(pattern.findall("!](skip) [read](first#ok) [a](last)") == ["first", "last"],
            "guarded pattern")
    parent = Path(wheel).resolve().parent
    require(PathIndex(parent).contains(parent, Path(wheel).name), "indexed wheel path")

    require(all(hasattr(s, name) for name in s.__all__), "missing public export")
    g = s.Graph()
    price, units = g.input(7), g.input(2)
    total = g.call(mul, price, units)
    order = g.compile(total, units)
    indexed = s.EditGraph(*g.plan(total, units))
    require(order.apply({}) == indexed.apply({}) == (14, 2), "initial graph")
    values = order.apply({units: 3})
    require(values == indexed.apply({1: 3}) == (21, 3), "edited graph")
    report = s.FixedRows(("units", "total"))
    require(report.encode((values[1], values[0])) == b'[["total",21],["units",3]]\n', "FixedRows")
    from speedups.nested import NestedQueries

    def choose(q, read, ask):
        return read(q) if q < 3 else ask(ask(2))

    for trust in (False, True):
        calc = NestedQueries((7, 7, 0), 4, choose, trusted=trust)
        require(calc.apply({}, (3,)) == (7,), "initial price")
        require(calc.apply({2: 1}, (3,)) == (7,), "switch supplier")
        require(calc.apply({1: 8}, (3, 2)) == (8, 1), "changed supplier")
        calc.clear()
        require(calc.apply({}, (3,)) == (8,), "price after clear")
    snapshots = s.SnapshotEncoder()
    require(snapshots.encode({"b": 7, "a": 7}, {7: 15}) == b'[["a",15],["b",15]]\n',
            "SnapshotEncoder")
    samples = s.RangeIndex([12, 8, 8, 150, 16, 90, 2])
    require(samples.median_low(0, 4) == 8 and samples.count_less(2, 7, 16) == 2, "RangeIndex")
    require(s.AdaptiveMap(str.upper)(["a", "b", "a"]) == ["A", "B", "A"], "AdaptiveMap")
    require(s.IntervalIndex([(1, 5), (3, 7)]).query(2, 6).peak == 2, "IntervalIndex")
    require(list(map_batches(str.upper, [["a", "a"]], max_entries=1)) == [["A", "A"]], "batches")

    def amount(item, read):
        return read(item) * read("qty")

    initial = {"tea": 4, "qty": 2}
    frames = [({}, ["tea"]), ({"qty": 3}, ["tea"])]
    require(list(map_edits(amount, initial, frames)) ==
            list(s.TrackedMap(amount, initial).stream(frames)) == [[8], [12]], "edits")
    pairs(s.BytePair)
    if native == "native":
        pairs(s.BytePair, build_pair(source))
        from speedups import fastwords, fasttop, fastdiff

        paths = Accelerator.build_all("all-engines")
        diff_path, top_path = paths.diff_path, paths.top_path
        bounds = fastdiff.load(diff_path).bounds
        require(bounds("aβ中z", "aβλz") == (2, 3, 2, 3), "native edit bounds")
        ranker = fasttop.load(top_path)((4, -2, 4), 2)
        old = ranker.apply(())
        require(ranker.apply(((1, 1 << 100),)) == (1, 0) and old == (0, 2),
                "native top-k")
        stream = fastwords.load(diff_path, top_path).from_first(b"one two one", 2)
        require(stream.apply(b"two two one") == (1, 0), "native word ranking")
        engine = Accelerator.from_native(*paths, verify=True, strategy="reuse")
        total = engine.edits(abs, lambda a, b: a + b, 0)
        require(total.backend == "native" and total.apply((2, -4)) == 6
                and total.edit(1, 2, (-7,)) == 9, "native ordered reductions")
        seats = engine.integers(lambda x, r: r("factor") * x, abs, {"factor": -2}, 2)
        require(seats.backend == "native" and seats((3, -1, 2)) == (0, 2) and
                seats((3, -1, 2), {"factor": 0}) == (0, 1), "native integer pipeline")
        ticket = seats.emit(("first", "next"), style="object")
        require(ticket.fields == {"factor": 0}
                and ticket((3, -1, 2), {"factor": 4}) == b'{"first":0,"next":2}'
                and seats.fields == {"factor": 0}, "derived native integer output")
        require(demo(engine)["integer_backend"] == "native", "combined native pipeline")
        require(plan(engine)["reports"][0]["last"] == {"first": 0, "second": 10},
                "automatic native stream plan")
        display = engine.watch(lambda x, r: r(x), {"A": 7, "B": 9}).emit(("a", "b"), style="object")
        require(display(("A", "B")) == b'{"a":7,"b":9}', "composed object writer")
        op = engine.map(abs).top(1)
        require(op((-7, 0, 2)) == (0,) and engine.bounds("aaa", "aa") == (2, 3, 2, 2),
                "explicit native accelerator")
        print("Native edit bounds, ordered top-k and word ranking passed.")
        if fast:
            from speedups import fastrows

            library = paths.row_path
            rows_binary = library
            writer = fastrows.load(library)(("x",))
            require(writer.encode((1,)) == b'[["x",1]]\n', "fastrows")
            print("Native fastrows passed.")
        if queries:
            from speedups import fastqueries

            library = paths.query_path
            make = fastqueries.load(library)
            engine = make((17, 22, 1), 4, lambda q, read, ask: read(q) if q < 3 else ask(ask(2)))
            require(engine.apply({}, (3,)) == (22,), "initial selection")
            require(engine.apply({2: 0}, (3, 1, 3)) == (17, 22, 17), "changed path")
            engine.clear()
            require(engine.apply({}, (3,)) == (17,), "lost current input")
            if hasattr(s, "prebuilt"):
                fast_make = s.prebuilt.load_queries(library)
                with_edits = fast_make((11, 13), 1, lambda q, read, ask: read(0) * read(1))
                send = s.prebuilt.load_rows(rows_binary)
                require(send(("x",)).encode(with_edits.apply({0: 3}, (0,))) ==
                        b'[["x",39]]\n', "prebuilt extensions")
            print("Native fastqueries passed.")
        if objects:
            from speedups import fastobjects

            writer = fastobjects.load(paths.object_path)()
            value = writer.encode({"β": 17, "a": False})
            require(value == '{"β":17,"a":false}'.encode(), "flat UTF-8 object")
            require(writer.clear() is None and writer.encode({}) == b"{}", "cleared object")
            print("Native fastobjects passed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheel", type=Path, help="trusted local .whl with its original filename")
    parser.add_argument("--native", action="store_true", help="build and test bundled C helpers")
    args = parser.parse_args()
    with TemporaryDirectory() as directory:
        work = Path(directory).resolve()
        wheel = work / args.wheel.name
        shutil.copyfile(args.wheel, wheel)
        version = verify_archive(wheel, Path(__file__).resolve().parents[1])
        shutil.copyfile(__file__, work / "check_wheel.py")
        launch = "import runpy, sys\nrunpy.run_path('check_wheel.py')['smoke'](*sys.argv[1:])"
        subprocess.run([sys.executable, "-I", "-B", "-S", "-c", launch, str(wheel), version,
                        "native" if args.native else "builtin"], cwd=work, check=True)
    print("Wheel imports, resources and examples verified.")


if __name__ == "__main__":
    main()
