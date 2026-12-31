"""Differential and stock multiplicity checks for the bakery calculation."""

import importlib.util
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def compare(workload, data):
    before = data.copy()
    expected = workload.direct(data)
    answer = solve(data)
    assert type(answer) is type(expected) is int and answer == expected
    assert data == before
    return answer


def check(workload):
    for seed in range(180):
        data = workload.generate(seed, seed % 19)
        answer = compare(workload, data)
        bakes, cartons = data["bakes"], data["cartons"]
        reversed_stock = {"bakes": bakes[::-1], "cartons": cartons}
        assert solve(reversed_stock) == answer
        doubled = {"bakes": bakes * 2, "cartons": cartons * 2}
        assert solve(doubled) == 4 * answer

    # All standard single-lot combinations, including exact lid contact.
    for height in range(50, 91, 5):
        for depth in range(55, 96, 5):
            data = {"bakes": ((height, 5, 12, 3),),
                    "cartons": ((depth, 10, 25, 5),)}
            answer = compare(workload, data)
            assert answer == (57 * 245 if height < depth else 0)

    # The first cake fits both cartons and the second fits only the deeper
    # one. Replicating the stock preserves those three compatible classes.
    bakes = ((50, 16, 12, 0), (70, 16, 12, 0))
    cartons = ((60, 12, 25, 0), (95, 12, 25, 0))
    data = {"bakes": bakes, "cartons": cartons}
    assert compare(workload, data) == 3 * 192 * 300
    copies = 256
    large = {"bakes": bakes * copies, "cartons": cartons * copies}
    assert solve(large) == 3 * (192 * copies) * (300 * copies) > 2**32
    print("All stock checks passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass the path to workload.py")
    spec = importlib.util.spec_from_file_location("stock_workload", sys.argv[1])
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    check(module)
