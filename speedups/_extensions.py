"""Explicit paths for optional built-in CPython accelerators."""
from __future__ import annotations

from pathlib import Path
from typing import NamedTuple


class NativePaths(NamedTuple):
    """Pass these paths positionally to Accelerator.from_native."""

    diff_path: Path
    top_path: Path
    program_path: Path
    query_path: Path
    row_path: Path
    object_path: Path
    edit_path: Path


def build_all(directory):
    """Compile seven components into separate folders without replacing any files."""
    from . import fastdiff, fasttop, fastprogram, fastqueries, fastrows, fastobjects, fastedits

    root = Path(directory).resolve()
    root.mkdir(parents=True, exist_ok=True)
    if any(root.iterdir()):
        raise ValueError("choose an empty output directory")
    return NativePaths(fastdiff.build(root / "diff"), fasttop.build(root / "top"),
                       fastprogram.build(root / "program"), fastqueries.build(root / "queries"),
                       fastrows.build(root / "rows"), fastobjects.build(root / "objects"),
                       fastedits.build(root / "edits"))


class Bindings(NamedTuple):
    bounds: object = None
    top: object = None
    words: object = None
    program: object = None
    queries: object = None
    rows: object = None
    objects: object = None
    edits: object = None


def load(diff_path, top_path, program_path, query_path, row_path, object_path, edit_path):
    """Resolve only explicitly supplied paths. No import path searches for binaries."""
    bounds = top = words = program = queries = rows = objects = edits = None
    if diff_path is not None:
        from .fastdiff import load as load_diff
        bounds = load_diff(diff_path).bounds
    if top_path is not None:
        from .fasttop import load as load_top
        top = load_top(top_path)
    if bounds or top:
        from .fastwords import load as load_words
        words = load_words(diff_path, top_path, native_diff=bounds is not None,
                           native_top=top is not None)
    if program_path is not None:
        from .fastprogram import load as load_program
        program = load_program(program_path)
    if query_path is not None:
        from .prebuilt import load_queries
        queries = load_queries(query_path)
    if row_path is not None:
        from .prebuilt import load_rows
        rows = load_rows(row_path)
    if object_path is not None:
        from .fastobjects import load as load_objects
        objects = load_objects(object_path)
    if edit_path is not None:
        from .fastedits import load as load_edits
        edits = load_edits(edit_path)
    return Bindings(bounds, top, words, program, queries, rows, objects, edits)
