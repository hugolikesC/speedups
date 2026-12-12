#!/usr/bin/env python3
"""Small differential checks and optional validation of a saved run."""
from argparse import ArgumentParser
from itertools import count
import json
from pathlib import Path

import bench
from bench import Campaign, join_now, joined, pack, require, scan
from report import render, verify


def boundaries():
    fixtures = [
        (), (b"",), (b"abc", b"def"), (b"ab", b"", b"c"),
        (b"a\0b", b"c\n\xff"), (b"\xc3", b"\xa9"),
        ("Café\n".encode(), "音楽".encode(), "🧩".encode()),
        (b"A"*50, b"B"*50, b"cccabc", b"defccc"),
    ]
    patterns = ("", "a", "A", "Aa", "abc", "def", "abcdef", "AABB", "b\0", "a\0b",
                "\n", "é", "Café", "café", "音楽", "🧩", "ÿ", "é\n音", "楽🧩", "def ")
    for files in fixtures:
        packed = pack(files)
        for q in patterns:
            expected = any(x.find(q.encode("utf-8")) >= 0 for x in files)
            require(scan(files, q) is expected and joined(packed, q) is expected
                    and join_now(files, q) is expected, "boundary disagreement")
    blocks = [{"blob": "id", "bytes": 4}]
    body = b"id blob 4\nab\n\0\n"
    require(bench.extract(blocks, body) == (b"ab\n\0",), "body framing")
    for bad in (body[:-1], body+b"!", b"bad"+body):
        try:
            bench.extract(blocks, bad)
        except AssertionError:
            continue
        raise AssertionError("accepted invalid frame")
    return len(fixtures)*len(patterns)


def full_fixture(ctx):
    files = ctx.ready["natural"][1]
    for q in ctx.meta["queries"]:
        pattern = q["pattern"]
        needle = pattern.encode("utf-8")
        actual = [i for i, f in enumerate(files) if f.find(needle) >= 0]
        require(actual == q["hits"], "match set differs")
        for name, (method, data) in ctx.ready.items():
            require(method(data, pattern) is bool(actual), f"lookup mismatch for {name}")
    require(sum(ctx.truth) == 26, "hit count")
    for name, expected in {"natural": 23443775, "small_first": 21325276,
                           "guarded": 22639562, "earliest": 24500089}.items():
        require(sum(q["charged"][name] for q in ctx.meta["queries"]) == expected,
                f"unexpected file charges for {name}")


def protocol(meta):
    # Exercise the full runner on tiny toy inputs with a synthetic counter.
    # Nothing from this plumbing check is saved as a measurement.
    files = (b"ab", b"cd")
    toy = Campaign.__new__(Campaign)
    toy.meta = meta
    toy.supplied = {}
    toy.rebuild = dict
    toy.patterns = ["bc", "ab", "x", "cd"]*8
    toy.truth = [False, True, False, True]*8
    toy.builders = {m: (lambda: files) for m in bench.METHODS}
    toy.builders["joined"] = lambda: pack(files)
    toy.ready = {m: (scan, files) for m in bench.METHODS}
    toy.ready.update(joined=(joined, pack(files)), join_now=(join_now, files))
    clock = bench.perf_counter_ns
    try:
        bench.perf_counter_ns = count().__next__
        synthetic = bench.measure(toy)
    finally:
        bench.perf_counter_ns = clock
    trial = json.loads(json.dumps(synthetic))
    text = render(trial)
    require("tied 24 times" in text and "native" in text.lower(), "report format")
    for kind in ("order", "charge", "lookup"):
        bad = json.loads(json.dumps(trial))
        if kind == "order":
            bad["sweeps"][0]["order"].reverse()
        elif kind == "charge":
            bad["data"]["queries"][0]["charged"]["guarded"] += 1
        else:
            bad["lookups"][0]["ns"]["joined"].pop()
        try:
            verify(bad)
        except AssertionError:
            continue
        raise AssertionError("accepted corrupted record")


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("--repo", type=Path, default=bench.DEFAULT_REPO)
    p.add_argument("--saved", type=Path)
    args = p.parse_args()
    examples = boundaries()
    ctx = Campaign(args.repo)
    full_fixture(ctx)
    protocol(ctx.meta)
    if args.saved:
        raw = json.loads(args.saved.read_bytes())
        verify(raw)
        require(raw["data"] == ctx.meta, "saved sources or fixture changed")
    print(f"PASS {examples} boundary checks, 338 files, 32 queries, 12 methods and protocol checks"
          + (", including saved record" if args.saved else ""))


if __name__ == "__main__":
    main()
