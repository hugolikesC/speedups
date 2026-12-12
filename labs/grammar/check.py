"""Reproducible, offline tests. Run from any directory using Python 3.10+."""
from io import BytesIO
from pathlib import Path

if __package__:
    from . import archive, bench, phrases
    from .tests import differential, inputs, slp
else:
    import archive
    import bench
    import phrases
    from tests import differential, inputs, slp


def require(ok, reason):
    if not ok:
        raise AssertionError(reason)


def round_trips():
    example = Path(__file__).with_name("sample.txt").read_bytes()
    cases = [b"", example, b"\r\nalpha\0beta\xa0\nlast\r", bytes(range(256)) * 2]
    checked = 0
    for data in cases:
        for policy in ("lines", "file", "1", "37"):
            records = archive.split(data, policy)
            for codec in archive.CODECS:
                blob = archive.pack(records, codec)
                require(blob == archive.pack(records, codec), "nondeterministic packing")
                parsed = archive.decode(blob)
                require(list(parsed) == records, "record boundaries")
                stream = BytesIO()
                archive.extract(parsed, stream, len(data))
                require(stream.getvalue() == data, "changed bytes")
                if records:
                    out = BytesIO()
                    archive.extract(parsed, out, len(data), -1)
                    require(out.getvalue() == records[-1], "negative index")
                if data:
                    try:
                        archive.extract(parsed, BytesIO(), len(data) - 1)
                    except ValueError:
                        pass
                    else:
                        raise AssertionError("output limit ignored")
                checked += 1
    for codec in archive.CODECS:
        rows = archive.split(example, "lines")
        a = archive.decode(archive.pack(rows, codec))
        require(archive.count(a, [b"level", b"north"]) == 10, "example count")
        require(archive.count(a, [b"\nnorth"]) == 0, "crossed a record boundary")
    small = phrases.Archive(phrases.encode([b"abcde"]), max_materialize=2)
    out = BytesIO()
    archive.extract(small, out, 5)
    require(out.getvalue() == b"abcde", "partial chunks")
    mirrored = archive.decode(archive.pack([example, b"tail"], reverse=True))
    require(mirrored[0] == example and mirrored[1] == b"tail", "front reversal")
    huge = phrases.Archive(phrases.encode_runs([[(b"xy", 10**12)]]))
    require(huge.part(0, -5) == b"yxyxy", "symbolic slice")
    require(archive.count(huge, [b"xyx"]) == 10**12 - 1, "symbolic count")
    print("stream round trips", checked, "plus example and symbolic checks")


def benchmark_controls():
    for name in bench.CASES:
        records = list(bench.generate(name, 4))
        patterns = bench.dictionary(name, records, 13)
        plan = bench.native_plan(patterns)
        expected = sum(bench.native_count(row, plan) for row in records)
        for codec, pack, read in bench.codecs(False):
            blob = pack(records)
            archive_data = read(blob)
            require(list(archive_data) == records, name + " " + codec + " decoding")
            if codec in archive.CODECS:
                require(archive.count(archive_data, patterns) == expected, name + " counts")
    print("benchmark controls", len(bench.CASES), "datasets")


def main():
    inputs.run()
    differential.run()
    slp.run()
    round_trips()
    benchmark_controls()
    print("all checks passed")


if __name__ == "__main__":
    main()
