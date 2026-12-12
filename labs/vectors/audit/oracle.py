"""Small, exact reference for real binary32 top-k search. Python 3.10+."""

from __future__ import annotations

from fractions import Fraction
from numbers import Complex, Real
from operator import index
from struct import Struct
from typing import Iterable, Iterator, NamedTuple


_FLOAT = Struct(">f")
_UINT = Struct(">I")
_DOT_DEN = 1 << 298
_MAX = float.fromhex("0x1.fffffep127")
_TINY = 2.0**-149


def _pack(x) -> bytes:
    """Convert a Python real through binary64 to finite IEEE binary32."""
    if isinstance(x, (str, bytes, bytearray)) or (
        isinstance(x, Complex) and not isinstance(x, Real)
    ):
        raise TypeError("a real coordinate is required")
    try:
        bits = _FLOAT.pack(float(x))
    except OverflowError as exc:
        raise ValueError("coordinate outside finite binary32") from exc
    if _UINT.unpack(bits)[0] & 0x7f800000 == 0x7f800000:
        raise ValueError("coordinate outside finite binary32")
    return bits


def f32(x) -> float:
    """Return the value represented by a finite binary32 coordinate."""
    return _FLOAT.unpack(_pack(x))[0]


def _units(x) -> int:
    """Represent a coordinate as an integer multiple of 2**-149."""
    bits = _UINT.unpack(_pack(x))[0]
    exponent = (bits >> 23) & 255
    mantissa = bits & 0x7fffff
    if exponent:
        mantissa = (mantissa | 0x800000) << (exponent - 1)
    return -mantissa if bits >> 31 else mantissa


def _vector(xs: Iterable[float], dim: int | None = None) -> tuple[int, ...]:
    if isinstance(xs, (str, bytes, bytearray)):
        raise TypeError("a vector of real coordinates is required")
    result = tuple(map(_units, xs))
    if not result or (dim is not None and len(result) != dim):
        raise ValueError("vectors must have a common positive dimension")
    return result


def _dot(a, b) -> int:
    return sum(x * y for x, y in zip(a, b, strict=True))


def exact_dot(a: Iterable[float], b: Iterable[float]) -> Fraction:
    """Exact rational dot product after binary32 conversion."""
    x = _vector(a)
    y = _vector(b, len(x))
    return Fraction(_dot(x, y), _DOT_DEN)


def _cos(dot: int, norm_a_sq: int, b) -> Fraction:
    if dot == 0:  # Includes both cases with a zero norm.
        return Fraction(0)
    return Fraction(dot * abs(dot), norm_a_sq * _dot(b, b))


def cosine_key(a: Iterable[float], b: Iterable[float]) -> Fraction:
    """Exact signed square of cosine, with zero for either zero vector."""
    x = _vector(a)
    y = _vector(b, len(x))
    return _cos(_dot(x, y), _dot(x, x), y)


def rank(query: Iterable[float], rows: Iterable[Iterable[float]], k: int,
         metric: str = "dot") -> list[int]:
    """Rank by decreasing exact score, then increasing input row index."""
    if metric not in ("dot", "cosine"):
        raise ValueError("metric must be 'dot' or 'cosine'")
    k = index(k)
    if k < 0:
        raise ValueError("k must be nonnegative")
    q = _vector(query)
    norm_q_sq = _dot(q, q) if metric == "cosine" else None
    scores = []
    for row in rows:
        x = _vector(row, len(q))
        d = _dot(q, x)
        scores.append(d if norm_q_sq is None else _cos(d, norm_q_sq, x))
    # Python's descending sort is stable, so ties preserve the row index.
    return sorted(range(len(scores)), key=scores.__getitem__, reverse=True)[:k]


class Case(NamedTuple):
    name: str
    query: list[float]
    rows: list[list[float]]
    k: int
    metric: str
    expected_indices: list[int]


def fixture_cases() -> Iterator[Case]:
    """Small hand-ordered cases. Unpack each as name, q, rows, k, metric, ids."""
    m, t = _MAX, _TINY
    normal = 2.0**-126
    yield Case("empty", [1.0], [], 1, "dot", [])
    yield Case("zero-k", [1.0], [[3.0]], 0, "cosine", [])
    yield Case("zero-query", [0.0, -0.0], [[-m, t], [0.0, 0.0], [m, m]],
               2, "cosine", [0, 1])
    yield Case("signed-zero", [-0.0, t], [[m, -0.0], [m, 0.0], [m, -t]],
               8, "dot", [0, 1, 2])
    yield Case("negative-query", [-t], [[m], [-m], [0.0], [-t], [t]],
               5, "cosine", [1, 3, 2, 0, 4])
    repeated = [[2., 0.], [0., -1.], [2., 0.], [1., -1.], [-1., 2.], [1., 0.]]
    yield Case("cut-ties-dot", [1., -2.], repeated, 3, "dot", [3, 0, 1])
    yield Case("cut-ties-cos", [1., -2.], repeated, 3, "cosine", [3, 1, 0])
    directions = [[-1., 0.], [-3., 4.], [-1., 1.], [0., 0.], [0., 1.],
                  [1., -1.], [3., 4.], [1., 0.], [m, 0.], [t, 0.],
                  [-t, 0.], [-m, 0.]]
    yield Case("quadrants", [1., 0.], directions, 12, "cosine",
               [7, 8, 9, 5, 6, 3, 4, 1, 2, 0, 10, 11])
    tiny = [[-t, t], [t, 0.], [normal, -t], [0., normal], [t, t], [-t, -t]]
    yield Case("subnormal-products", [t, t], tiny, 6, "dot", [3, 2, 4, 1, 0, 5])
    n = float(2**24 - 2)
    products = [[n + 1, -n, 0.], [0., 0., 0.], [-(n + 1), n, 0.],
                [0., 0., 1.], [0., 0., -1.]]
    yield Case("unit-product-residual", [n - 1, n, 1.], products, 5,
               "dot", [2, 3, 1, 0, 4])
    cancel = [[0., .5, 0.], [m, 1., -m], [m, -1., -m], [m, 0., -m],
              [-m, 1., m], [0., -.5, 0.]]
    yield Case("huge-cancel-dot", [m, 1., m], cancel, 6, "dot", [1, 4, 0, 3, 5, 2])
    yield Case("huge-cancel-cos", [m, 1., m], cancel, 6, "cosine", [0, 1, 4, 3, 2, 5])
    midpoint = [[1., 2.**-53, 0.], [1., 2.**-53, 2.**-100],
                [1., 2.**-53, -2.**-100], [1., 0., 0.]]
    yield Case("binary64-midpoint", [1., 1., 1.], midpoint, 4, "dot", [1, 0, 2, 3])
    residuals = [[m, -m, c*t] for c in (0, -1, 1, 2, -2)]
    yield Case("subnormal-square-cos", [m, m, t], residuals, 5, "cosine",
               [3, 2, 0, 1, 4])
    near = [[1., 0.], [1., -t], [1., t], [1., 2*t], [-1., 0.], [-1., -t], [-1., t]]
    yield Case("tiny-increment", [1., t], near, 7, "dot", [3, 2, 0, 1, 6, 4, 5])
    yield Case("tilted-near-parallel", [1., t], near, 7, "cosine", [2, 3, 0, 1, 6, 4, 5])
    skew = [[-m, t], [-t, m], [t, -m], [0., 0.], [0., t], [-t, -m], [2*t, m], [m, t]]
    yield Case("almost-orthogonal", [t, 0.], skew, 8, "cosine",
               [7, 6, 2, 3, 4, 1, 5, 0])


def cancellation_cases(dimensions=(3, 7, 8, 9, 16, 17, 32, 33, 65, 129)) -> Iterator[Case]:
    """A small residual between opposite products in selected vector lanes."""
    for dim in dimensions:
        if dim < 3:
            raise ValueError("cancellation requires dimension >= 3")
        for tag, a, b in (("unit", 2.0**50, 1.), ("extreme", _MAX, _TINY)):
            def vector(x, y, z):
                v = [0.] * dim
                v[0], v[dim // 2], v[-1] = x, y, z
                return v
            q = vector(a, b, a)
            # Exact dot is coefficient * b**2. Norm depends on its magnitude.
            coeff = [-1, 0, 2, 1, -2, 3, -3, 1, 3]
            rows = [vector(a, c*b, -a) for c in coeff]
            order = [5, 8, 2, 3, 7, 1, 0, 4, 6]
            for metric in ("dot", "cosine"):
                for k in (1, 4, len(rows)):
                    yield Case(f"residue-{dim}-{tag}-{metric}-{k}", q, rows,
                               k, metric, order[:k])


def parallel_cases(row_counts=(9, 33, 65, 257)) -> Iterator[Case]:
    """Distinct near-parallel rows rounding to cosine +1 or -1 in binary64."""
    for n in row_counts:
        if not 3 <= n <= 2**24:
            raise ValueError("use between 3 and 2**24 rows")
        for tag, a, b in (("unit", 1., 2.0**-54), ("extreme", _MAX, _TINY)):
            for sign in (1, -1):
                # The last index wins. The two preceding rows tie for second.
                magnitudes = list(range(n - 1, -1, -1)) if sign > 0 else list(range(n))
                magnitudes[-3] = magnitudes[-2]
                rows = [[sign * a, j*b] for j in magnitudes]
                q = [a, 0.]
                order = [n - 1, n - 3, n - 2, *range(n - 4, -1, -1)]
                for k in (1, 2, n):
                    yield Case(f"parallel-{tag}-{sign}-{n}-{k}", q, rows,
                               k, "cosine", order[:k])


def stress_cases() -> Iterator[Case]:
    yield from cancellation_cases()
    yield from parallel_cases()


def check_cases(runner, cases: Iterable[Case] | None = None) -> int:
    """Call runner(query, rows, k, metric) on each case and require its ID order."""
    if cases is None:
        cases = fixture_cases()
    count = 0
    for name, q, rows, k, metric, expected in cases:
        actual = list(runner(q, rows, k, metric))
        if actual != expected:
            raise AssertionError(f"{name}: expected {expected}, received {actual}")
        count += 1
    return count
