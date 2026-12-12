"""Render one UTF-8 document from stdin to stdout, optionally using SQLite."""
from __future__ import annotations

import argparse
from contextlib import nullcontext
from dataclasses import asdict
import json
import sqlite3
import sys
import unicodedata

if __package__:
    from .cache import SQLiteCache
    from .reuse import Policy, process
    from .workloads import category_index, transform
else:
    from cache import SQLiteCache
    from reuse import Policy, process
    from workloads import category_index, transform


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=("html", "category"))
    parser.add_argument("--mode", choices=("fixed", "anchor", "cdc", "paragraph"),
                        default="anchor")
    parser.add_argument("--cache", metavar="FILE", help="SQLite file storing plaintext blocks")
    parser.add_argument("--stats", action="store_true", help="write JSON statistics to stderr")
    args = parser.parse_args()
    if args.task == "html":
        namespace, worker = b"html-v1", transform
    else:
        namespace = b"category-v1/"+unicodedata.unidata_version.encode()
        worker = category_index
    policy = Policy(args.mode)
    try:
        data = sys.stdin.buffer.read()
        store = SQLiteCache(args.cache) if args.cache else nullcontext()
        with store as cache:
            result = process(data, worker, policy=policy, namespace=namespace, cache=cache)
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.exit(1, f"render: {exc}\n")
    sys.stdout.buffer.writelines(result.outputs())
    if args.stats:
        print(json.dumps(asdict(result.stats), sort_keys=True), file=sys.stderr)


if __name__ == "__main__":
    main()
