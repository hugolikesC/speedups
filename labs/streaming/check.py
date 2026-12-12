"""Run the complete local streaming suite. No network or installed package needed."""

from __future__ import annotations

import argparse
import ast
from importlib import import_module
import json
from pathlib import Path
import platform
import sys
import unittest

if __package__:
    from . import fixtures, native
    from .consumer import FeedConsumer
    from .reference import parse_sse
    from .sse import SSEParser
else:
    import fixtures
    import native
    from consumer import FeedConsumer
    from reference import parse_sse
    from sse import SSEParser


ROOT = Path(__file__).resolve().parent


def _verify_feeds(parser_type):
    """Cross-check complete records, incremental updates and final summaries."""
    runs = 0
    for records in (fixtures.log_records, fixtures.metric_records, fixtures.mixed_records):
        rows = list(records(53))
        target = FeedConsumer(max_logs=6)
        updates = [target.accept_json(json.dumps(r, ensure_ascii=False)) for r in rows]
        summary = target.finish()
        for named in (False, True):
            for eol in (b"\n", b"\r\n", b"\r"):
                raw = b"".join(fixtures.frames(rows, named=named, eol=eol))
                expected = parse_sse(raw)
                for size in (1, 37, 4096):
                    chunks = fixtures.chunks(raw, size)
                    receiver = parser_type()
                    agg = FeedConsumer(max_logs=6)
                    actual = []
                    for i, block in enumerate(chunks):
                        decode = receiver.iter_feed if i % 2 else receiver.feed
                        actual.extend(decode(block))
                    actual.extend(receiver.finish())
                    if actual != expected or [agg.accept(e) for e in actual] != updates:
                        raise RuntimeError("chunking changed a log or metric update")
                    if agg.finish() != summary:
                        raise RuntimeError("incremental aggregate disagrees with input rows")
                    runs += 1
    return runs


def verify(compiled=None, *, verbose=False):
    for source in sorted(ROOT.glob("*.py")):
        ast.parse(source.read_text(encoding="utf-8"), source.name, feature_version=(3, 10))

    suite = unittest.TestSuite()
    for path in sorted(ROOT.glob("test_*.py")):
        mod = import_module("." + path.stem, __package__) if __package__ else import_module(path.stem)
        if compiled and path.stem == "test_sse":
            mod.PARSERS = (mod.ReferenceParser, SSEParser, compiled)
        if compiled and path.stem == "test_filters":
            mod.BACKENDS = (SSEParser, compiled)
        suite.addTests(unittest.defaultTestLoader.loadTestsFromModule(mod))
    if not suite.countTestCases():
        raise RuntimeError("no test modules found")
    result = unittest.TextTestRunner(verbosity=2 if verbose else 1).run(suite)
    if not result.wasSuccessful():
        raise SystemExit(1)
    factories = [SSEParser] if compiled is None else [SSEParser, compiled]
    combinations = sum(_verify_feeds(c) for c in factories)
    return {
        "python": platform.python_version(),
        "implementation": platform.python_implementation(),
        "backends": [c.__name__ for c in factories],
        "python_3_10_syntax": True,
        "tests": result.testsRun,
        "feed_replays": combinations,
        "ok": True,
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("-v", "--verbose", action="store_true")
    cli.add_argument("--json", action="store_true")
    native.options(cli)
    args = cli.parse_args()
    if sys.version_info < (3, 10):
        cli.error("Python 3.10 or newer required")
    with native.optional(args) as compiled:
        result = verify(compiled, verbose=args.verbose)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"Passed {result['tests']} tests and {result['feed_replays']} feed replays "
              f"on {result['implementation']} {result['python']}.")
        print("Backends checked", ", ".join(result["backends"]))


if __name__ == "__main__":
    main()
