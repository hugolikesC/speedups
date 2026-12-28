"""Build and load the optional checked integer program engine explicitly."""
from __future__ import annotations

from pathlib import Path
from typing import NamedTuple

from . import _native_build


__all__ = ("build", "load", "ProgramStats")


class ProgramStats(NamedTuple):
    """Counts from the last successful frame, or zero before use and after clear."""

    inputs: int
    evaluations: int
    downstream: int
    strategy: str


class _Program:
    __slots__ = ("_engine", "__weakref__")

    def __init__(self, engine):
        self._engine = engine

    def apply(self, items: tuple[int, ...], changes: dict[str, int]) -> tuple[int, ...]:
        """Apply all field changes atomically and return the complete frame reply."""
        try:
            return self._engine.apply(items, changes)
        except StopIteration as exc:
            raise RuntimeError("a program callback raised StopIteration") from exc

    @property
    def fields(self) -> dict[str, int] | None:
        """Return the current field snapshot without exposing live state."""
        getter = getattr(self._engine, "fields", None)
        if getter is None:
            raise RuntimeError("rebuild the native integer program to inspect its fields")
        return getter()

    @property
    def stats(self) -> ProgramStats:
        return ProgramStats(*self._engine.stats())

    def clear(self) -> None:
        """Forget memoized replies and counters, keeping the current field values."""
        self._engine.clear()


def build(directory: str | Path) -> Path:
    """Compile the optional C extension into a new or empty directory."""
    return _native_build.build(directory, "_fused", "fused.c")


def load(path: str | Path):
    """Load an explicitly trusted binary and return make(score, post, initial, k, capacity)."""
    return _factory(_native_build.load(path, "_fused"))


def _factory(core):
    if not callable(getattr(core, "make", None)):
        raise ImportError("missing integer program factory")

    def make(score, post, initial, k, capacity, *, adaptive=False):
        """Create one stream of pure integer callbacks over complete item tuples.

        With initial=None, call score(item). A plain initial dict fixes a field
        set and enables score(item, read). The second callback is post(score).
        Use k=None for all results or a positive k for stable position ranking.
        Set capacity to zero for fresh evaluation, or a positive integer to
        bound each of the two caches. Use one caller at a time.
        """
        return _Program(core.make(score, post, initial, k, capacity, adaptive))

    # Previously built libraries still support the ordinary program factory.
    # The complete-job method is optional and has a portable fallback.
    first = getattr(core, "first", None)
    if callable(first):
        make.first = first
    return make


if __name__ == "__main__":
    import argparse
    import subprocess

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    args = cli.parse_args()
    try:
        artifact = build(args.directory)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        cli.error(str(error))
    print(artifact)
