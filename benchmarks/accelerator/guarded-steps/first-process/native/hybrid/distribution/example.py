"""Example of both interfaces using only files next to this script."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import instant_loop
import stepfast_native as steps

position = b"""def initial(seed):
    return 0, seed
def step(height, rise):
    return height + rise, rise + 2
"""
squares = b"""def total(n):
    value = 0
    for i in range(n):
        value += i * i
    return value
"""


def main():
    n = 1_000_000
    endpoint = steps.report(position, 1, n)
    total = instant_loop.report(squares, "total", n)
    if endpoint["state"] != (n * n, 2 * n + 1):
        raise RuntimeError("position mismatch")
    if total["value"] != n * (n-1) * (2*n-1) // 6:
        raise RuntimeError("square sum mismatch")
    print("Endpoint and work counts", endpoint)
    print("Sum and work counts", total)


if __name__ == "__main__":
    main()
