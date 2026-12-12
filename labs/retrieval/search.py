#!/usr/bin/env python3
"""Rank local text and emit one JSON object per query."""
from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Iterator
from contextlib import ExitStack, nullcontext
from dataclasses import asdict
from pathlib import Path

if __package__:
    from .excerpts import prepare_excerpts
    from .sparse import SparseBM25, search_batch
else:
    from excerpts import prepare_excerpts
    from sparse import SparseBM25, search_batch


def read_lines(filename: str) -> Iterator[str]:
    """One UTF-8 record per line, including blank lines. A dash uses stdin."""
    source = nullcontext(sys.stdin) if filename == "-" else open(
        filename, "r", encoding="utf-8-sig"
    )
    with source as stream:
        for line in stream:
            yield line.removesuffix("\n").removesuffix("\r")


def read_documents(filename: str, *, jsonl: bool = False,
                   field: str = "text") -> Iterator[str]:
    """Read plain lines, JSON strings, or objects with a single text field."""
    for number, line in enumerate(read_lines(filename), start=1):
        if not jsonl:
            yield line
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"invalid JSON at line {number}") from exc
        if isinstance(value, dict):
            value = value.get(field)
        if not isinstance(value, str):
            raise ValueError(f"line {number} needs a string or a string field {field!r}")
        yield value


def _parse(argv: list[str] | None):
    p = argparse.ArgumentParser(description=__doc__)
    corpus = p.add_mutually_exclusive_group(required=True)
    corpus.add_argument("--text", metavar="FILE", help="one document per line, '-' for stdin")
    corpus.add_argument("--jsonl", metavar="FILE", help="JSON strings or objects, '-' for stdin")
    corpus.add_argument("--index", type=Path, help="open a saved search index read-only")
    p.add_argument("--field", default="text", help="text field in JSON objects (default text)")
    p.add_argument("--save-index", type=Path, help="create an index at a new path")
    p.add_argument("-q", "--query", action="append", default=[], help="repeatable query")
    p.add_argument("--queries", metavar="FILE", help="additional queries, one per line, '-' for stdin")
    p.add_argument("-k", "--limit", type=int, default=5, help="number of results, default 5")
    p.add_argument("--positive-only", action="store_true", help="omit zero-score results")
    p.add_argument("--excerpt-bytes", type=int, help="include ranked JSONL excerpts of source lines")
    p.add_argument("--explain", action="store_true", help="include work counts and search plan")
    p.add_argument("--native-library", type=Path, help="use an explicitly built local scorer")
    a = p.parse_args(argv)
    if not a.query and a.queries is None and a.save_index is None:
        p.error("provide -q, --queries or --save-index")
    if a.limit < 0 or (a.excerpt_bytes is not None and a.excerpt_bytes < 0):
        p.error("limits must be nonnegative")
    if a.queries == "-" and "-" in (a.text, a.jsonl):
        p.error("stdin can supply either documents or queries")
    if a.index and (a.save_index or a.native_library or a.excerpt_bytes is not None):
        p.error("--index supports ranking and --explain. Other options require source text")
    if a.native_library and a.explain:
        p.error("--explain requires the Python scorer")
    return a


def main(argv: list[str] | None = None) -> None:
    args = _parse(argv)
    prepared = None
    with ExitStack() as stack:
        if args.index or args.save_index:
            if __package__:
                from .storage import DiskBM25, save
            else:
                from storage import DiskBM25, save
        if args.index:
            once = len(args.query) == 1 and args.queries is None and not args.explain
            index = stack.enter_context(DiskBM25(args.index, single_query=once))
        else:
            source = read_documents(args.text if args.text is not None else args.jsonl,
                                    jsonl=args.jsonl is not None, field=args.field)
            documents = list(source) if args.excerpt_bytes is not None else source
            if not (args.native_library or args.explain or args.save_index or args.queries):
                prepared = iter(search_batch(documents, args.query, args.limit))
            else:
                index = SparseBM25(documents)
            if args.save_index:
                save(index, args.save_index)
            if args.native_library:
                if __package__:
                    from .native import NativeBM25
                else:
                    from native import NativeBM25
                index = NativeBM25(index, args.native_library)

        def queries() -> Iterator[str]:
            yield from args.query
            if args.queries is not None:
                yield from read_lines(args.queries)

        for query in queries():
            result = {"query": query}
            if prepared is not None:
                hits = next(prepared)
            elif args.explain:
                hits, stats = index.explain(query, args.limit)
                result["work"] = asdict(stats)
            else:
                hits = index.search(query, args.limit)
            result["hits"] = [{"id": doc, "score": score} for doc, score in hits
                              if not args.positive_only or score > 0]
            if args.excerpt_bytes is not None:
                excerpts = prepare_excerpts(documents, hits, args.excerpt_bytes)
                result["excerpt_jsonl"] = excerpts.text
                result["excerpt_bytes"] = excerpts.byte_count
            print(json.dumps(result, ensure_ascii=False, separators=(",", ":"), allow_nan=False))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as exc:
        raise SystemExit(str(exc)) from exc
