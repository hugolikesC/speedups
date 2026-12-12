"""Run bounded binary tape programs with a native exact accelerator."""

from __future__ import annotations

import argparse
import json
import os
import shlex
import subprocess
import sys
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

STATES = "ABCDEFGHIJKLMNOPQRSTUVWXY"
ENGINES = ("literal", "block", "strip", "auto")
MAX_STEPS = 1 << 60
MAX_SEED = 1_000_000
MAX_FULL = 10_000_000


@dataclass(frozen=True)
class Query:
    """One run. Character i of bits initializes address offset+i."""

    name: str
    table: str
    bits: str = ""
    offset: int = 0
    start: str = "A"
    steps: int = 1_000_000


@dataclass(frozen=True)
class Result:
    """Final observation and disjoint transition counts."""

    name: str
    steps: int
    state: str
    head: int
    low: int
    high: int
    ones: int
    tape: str
    literal: int
    cached: int
    repeated: int
    cycles: int
    affine: int
    work: int
    visits: int


def build(directory: Path) -> Path:
    """Compile the bundled C++17 source into the requested build directory."""
    directory = Path(directory).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    dest = directory / "tape-native"
    env = os.environ.copy()
    if sys.platform == "darwin" and not env.get("SDKROOT"):
        env["SDKROOT"] = subprocess.check_output(
            ["xcrun", "--show-sdk-path"], text=True
        ).strip()
    compiler = shlex.split(env.get("CXX", "c++"))
    if not compiler:
        raise ValueError("CXX must name a C++17 compiler")
    source = Path(__file__).resolve().with_name("tape.cpp")
    subprocess.run(
        [*compiler, "-std=c++17", "-O3", "-Wall", "-Wextra", str(source), "-o", str(dest)],
        env=env, check=True,
    )
    return dest


def _integer(name: str, x: int, least: int, most: int) -> None:
    if type(x) is not int or not least <= x <= most:
        raise ValueError(f"{name} must be an integer from {least} to {most}")


def _request(q: Query) -> str:
    if not isinstance(q.name, str) or not isinstance(q.table, str):
        raise ValueError("name and table must be strings")
    rows = q.table.split("_")
    if not 1 <= len(rows) <= len(STATES) or any(len(row) != 6 for row in rows):
        raise ValueError("expected 1 to 25 rows of two three-character actions")
    active = STATES[:len(rows)]
    if not isinstance(q.start, str) or len(q.start) != 1 or q.start not in active:
        raise ValueError("start must be a declared state")
    for row in rows:
        for action in (row[:3], row[3:]):
            b, direction, target = action
            if b not in "01" or direction not in "LR" or target not in active + "Z":
                raise ValueError(f"invalid action {action!r}")
    if not isinstance(q.bits, str) or len(q.bits) > MAX_SEED or set(q.bits) - {"0", "1"}:
        raise ValueError("bits must contain at most one million binary digits")
    _integer("offset", q.offset, -MAX_SEED, MAX_SEED)
    _integer("steps", q.steps, 0, MAX_STEPS)
    return f"{q.table} {q.start} {q.steps} {q.offset} {q.bits or '-'}\n"


def run_many(
    binary: Path, queries: Iterable[Query], *, engine: str = "auto", width: int = 12,
    output: str = "summary", work: int = 50_000_000,
) -> list[Result]:
    """Run an ordered batch sharing only validated block transitions.

    All names remain on the Python side and may repeat. Any invalid input or
    exhausted resource cap fails the whole call, with no partial answers.
    """
    if engine not in ENGINES or output not in ("summary", "full"):
        raise ValueError("unsupported engine or output style")
    _integer("width", width, 1, 16)
    _integer("work", work, 1, 1_000_000_000)
    items = list(queries)
    if not items:
        return []
    request = "".join(_request(q) for q in items)
    proc = subprocess.run(
        [str(Path(binary).resolve()), engine, str(width), output, str(work)],
        text=True, input=request, capture_output=True,
    )
    if proc.returncode:
        raise RuntimeError(proc.stderr.strip() or f"native exit {proc.returncode}")
    lines = proc.stdout.splitlines()
    if len(lines) != len(items):
        raise RuntimeError("incomplete native response")
    results = []
    for q, line in zip(items, lines):
        fields = line.split("\t")
        if len(fields) != 14:
            raise RuntimeError("malformed native response")
        r = Result(q.name, int(fields[0]), fields[1], *map(int, fields[2:6]),
                   fields[6], *map(int, fields[7:]))
        if r.literal + r.cached + r.repeated + r.cycles + r.affine != r.steps:
            raise RuntimeError("inconsistent native clock")
        if r.steps > q.steps or (r.steps != q.steps and r.state != "Z"):
            raise RuntimeError("incomplete native result")
        if not r.low <= r.head <= r.high or not 0 <= r.ones <= r.high-r.low+1:
            raise RuntimeError("inconsistent native extent")
        if output == "full" and (len(r.tape) != r.high-r.low+1 or r.tape.count("1") != r.ones):
            raise RuntimeError("inconsistent native tape")
        results.append(r)
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("table", help="underscore-separated pairs of actions, for example 1RA0RZ")
    parser.add_argument("--binary", type=Path, help="use a previously compiled tape-native binary")
    parser.add_argument("--bits", default="")
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--start", default="A")
    parser.add_argument("--steps", type=int, default=1_000_000)
    parser.add_argument("--engine", choices=ENGINES, default="auto")
    parser.add_argument("--width", type=int, default=12)
    parser.add_argument("--work", type=int, default=50_000_000)
    parser.add_argument("--full", action="store_true")
    args = parser.parse_args()
    q = Query("run", args.table, args.bits, args.offset, args.start, args.steps)
    try:
        _request(q)
        with tempfile.TemporaryDirectory() as temp:
            binary = args.binary or build(Path(temp))
            result, = run_many(binary, [q], engine=args.engine, width=args.width,
                               work=args.work, output="full" if args.full else "summary")
        print(json.dumps(asdict(result), indent=2))
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
