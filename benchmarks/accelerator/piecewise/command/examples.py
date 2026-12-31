"""Example inputs with exact answers for the Curve executable."""
import argparse
import json
from pathlib import Path
from subprocess import PIPE, run

CASES = {
    "orders": ([12, ["if", "<", 0, 1, -10, ["*", 2, "x"], 25]], 140),
    "isolated": ([10**15, ["if", "==", 1, -2 * (10**15 - 1), (10**15 - 1)**2, -4, 0]], -4),
    "lighting": ([10, ["*", ["if", "<=", 1, -9, 14, 3, 2],
                       ["if", "<=", 1, -13, 40, 7, 5]]], 152),
    "trend": ([10**15, ["*", "x", "x"]], (10**15 - 1) * 10**15 * (2 * 10**15 - 1) // 6),
    "empty": ([0, ["*", "x", 700]], 0),
    "rebates": ([7, ["*", ["-", "x", 2], ["+", "x", 3]]], 70),
}


def files():
    for label, (request, answer) in CASES.items():
        yield label + ".json", (json.dumps(request) + "\n").encode("ascii")
        yield label + ".txt", f"{answer}\n".encode("ascii")


def check(binary):
    for label, (job, answer) in CASES.items():
        result = run([str(binary)], input=json.dumps(job).encode("ascii"), stdout=PIPE, stderr=PIPE, timeout=10)
        if result.returncode or result.stderr or result.stdout != f"{answer}\n".encode("ascii"):
            raise ValueError(label)
    for data in (b'[0,["?",1,2]]', b'[1,1000001]', b'[1.5,2]', b'[2,0] [1,1]', b'[1,"y"]', b' ' * 65537):
        result = run([str(binary)], input=data, stdout=PIPE, stderr=PIPE, timeout=10)
        if result.returncode != 2 or result.stdout or not result.stderr:
            raise ValueError("invalid input accepted")
    print("Six exact answers and six input rejections verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("binary", type=Path)
    check(parser.parse_args().binary.resolve(strict=True))
