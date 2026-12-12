"""Small CPU-only benchmark. Rank catalog entries by weighted L1 distance."""
from heapq import nsmallest

from . import Request, Result

__all__ = ("requests", "call")

# Each entry has three integer features. The tuple index is its stable row ID.
_ROWS = tuple(((97*i + 31) % 1009, (13*i + i*i) % 251, (71*i + 8) % 127)
              for i in range(1024))
_TARGETS = ((150, 220, 12), (775, 80, 64), (430, 120, 45), (905, 170, 108))


def requests() -> tuple[Request, ...]:
    """Twelve rounds of four lookups. Equal requests are distinct instances."""
    return tuple(Request("lookup", n % len(_TARGETS)) for n in range(48))


def call(request: Request) -> Result:
    """Return the eight closest row IDs, preferring smaller IDs on ties."""
    if request.tool != "lookup" or request.key >= len(_TARGETS):
        raise ValueError("expected lookup with index 0 to 3")
    x, y, z = _TARGETS[request.key]
    nearest = nsmallest(8, ((abs(a-x) + 2*abs(b-y) + 4*abs(c-z), i)
                            for i, (a, b, c) in enumerate(_ROWS)))
    return Result(request.tool, request.key, ",".join(str(i) for _, i in nearest))
