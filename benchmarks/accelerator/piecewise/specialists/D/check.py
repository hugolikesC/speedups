"""Compare small invoices with the direct loop and large ones with endpoint sums."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def polynomial(guard, x):
    _, _, a, b, c, _, _ = guard
    return (a * x + b) * x + c


def point(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    op = node[0]
    if op == "if":
        q = polynomial(node, x)
        assert node[1] in ("<", ">=")
        hit = q < 0 if node[1] == "<" else q >= 0
        return point(node[5] if hit else node[6], x)
    a, b = point(node[1], x), point(node[2], x)
    assert op in ("+", "*")
    return a + b if op == "+" else a * b


def boundaries(node, n, cuts):
    if type(node) is not tuple:
        return
    if node[0] == "if":
        assert node[2] >= 0 and node[3] > 0
        lo, hi = 0, n
        while lo < hi:
            mid = (lo + hi) // 2
            if polynomial(node, mid) < 0:
                lo = mid + 1
            else:
                hi = mid
        assert lo == 0 or polynomial(node, lo - 1) < 0
        assert lo == n or polynomial(node, lo) >= 0
        cuts.add(lo)
    boundaries(node[-2], n, cuts)
    boundaries(node[-1], n, cuts)


def endpoint_sum(n, expr):
    # Every guard is constant between consecutive cuts. Each resulting
    # charge is affine, so its first and last values give the exact mean.
    cuts = {0, n}
    boundaries(expr, n, cuts)
    ordered = sorted(cuts)
    result = 0
    for left, right in zip(ordered, ordered[1:]):
        a, b = point(expr, left), point(expr, right - 1)
        width = right - left
        mid = (left + right - 1) // 2
        assert (point(expr, mid) - a) * (width - 1) == (b - a) * (mid - left)
        part, remainder = divmod((a + b) * width, 2)
        assert remainder == 0
        result += part
    return result


def main():
    spec = spec_from_file_location("assigned_workload", sys.argv[1])
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)

    def verify(seed, n, small):
        length, expr = workload.generate(seed, n)
        assert length == n
        actual = solve(n, expr)
        assert type(actual) is int
        if small:
            assert actual == workload.direct(n, expr), (seed, n)
        assert actual == endpoint_sum(n, expr), (seed, n)
        return expr

    starts = {}
    for seed in range(384):
        expr = verify(seed, seed // 2, True)
        starts.setdefault(expr[1][1][1], seed)
    for seed in (-1, 0, 2**100, -(10**60)):
        for n in (0, 1, 2, 7, 19, 127):
            verify(seed, n, True)

    # With s=48, five shipments reach exactly 250. With s=28, 25
    # shipments reach exactly 1000. Check either side of each equality.
    for start, length in ((48, 5), (28, 25)):
        for n in (length - 1, length, length + 1):
            expr = verify(starts[start], n, True)
            price = expr[1][2]
            target = price if length == 5 else price[5]
            assert polynomial(target, length - 1) == 0

    # For each starting size the fee applies strictly before carton 48.
    for start, seed in starts.items():
        boundary = max(0, 48 - start)
        for n in (max(0, boundary - 1), boundary, boundary + 1):
            verify(seed, n, True)
        for n in (10**6 + 3, 2**40 - 1, 10**15 - 1, 10**15):
            verify(seed, n, False)
    print(414 + 3 * len(starts), "small checks and", 4 * len(starts), "large checks passed.")


if __name__ == "__main__":
    main()
