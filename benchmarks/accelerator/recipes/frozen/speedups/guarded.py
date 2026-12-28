"""Literal-first search for tokens with a fixed disallowed prefix."""
from __future__ import annotations

import re
from typing import overload


@overload
def compile_guarded(marker: str, unless: str, suffix: str) -> re.Pattern[str]: ...


@overload
def compile_guarded(marker: bytes, unless: bytes, suffix: bytes) -> re.Pattern[bytes]: ...


def compile_guarded(marker, unless, suffix):
    """Compile a literal marker, except after a literal, and a regex suffix.

    All arguments must share the same plain type, str or bytes. The two
    literals must be nonempty. The suffix is trusted regular-expression
    source interpreted as a group, with no change to capture numbering.
    The reference expression is (?<!guard)marker(?:suffix), with both
    guard and marker escaped. This returns an ordinary compiled pattern,
    whose .pattern intentionally differs from that reference.

    A rejected position can overlap the next valid match. The engine
    handles that case, including when a search starts inside a string.
    This ordering can help searches for sparse markers. Dense markers or
    frequent guard rejection need not benefit.
    """
    kind = type(marker)
    if (kind is not str and kind is not bytes) or type(unless) is not kind or type(suffix) is not kind:
        raise TypeError("use three plain str arguments or three plain bytes arguments")
    if not marker or not unless:
        raise ValueError("marker and unless must both be nonempty")
    start = re.escape(marker)
    # At the end of a matched marker, looking back by its length plus
    # the guard length observes precisely the original preceding text
    # followed by the marker just consumed. The extra pieces do not
    # capture or advance the match.
    forbidden = re.escape(unless + marker)
    if kind is str:
        return re.compile(start + "(?<!" + forbidden + ")(?:" + suffix + ")")
    return re.compile(start + b"(?<!" + forbidden + b")(?:" + suffix + b")")
