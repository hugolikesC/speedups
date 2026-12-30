"""Compare the reusable Python paths with a byte-for-byte reference."""

import argparse
import json
from pathlib import Path
import random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_inputs
import rank
from reference import reference


def cases():
    rng = random.Random(45932)
    labels = ["Z", "z", "a", "", "İ", "ß", "SS", "Straße", "STRASSE", "Σ", "ς",
              "\t\r\n\"\\", "\x00", "😺", "\U00010400", "\U00010428", "a\u0300", "à"]
    for size in (0, 1, 2, 15, 64, 80, 255, 256, 257, 512):
        lines = []
        for i in range(size):
            key = rng.choice([-(1 << 63), (1 << 63) - 1, -1, 0, 123])
            values = [rng.choice(labels), rng.choice(labels)]
            data = json.dumps(values, ensure_ascii=i % 2 == 0, separators=(",", ":"))
            line = f"{key}\t{data}\t{size - i:05d}  \n".encode()
            lines.append(lines[-1] if i % 9 == 8 else line)
        yield b"".join(lines), "labels"
    job = next(j for j in make_inputs.jobs() if j["code"] == "Z409")
    yield make_inputs.make(job), "rooms"


def check(folder=None):
    count = 0
    for data, kind in cases():
        methods = ["Pairs", "Scan", "Buckets", "Inline"]
        if folder:
            methods.extend(["Portable", "Native"])
            if kind == "labels":
                methods.append("File")
        oracle = reference if kind == "labels" else make_inputs.room_answer
        for k in (None, 0, 1, 2, 16, 63, 64, 65, 409, 512, 513, 10**100):
            answer = oracle(data, k)
            for method in methods:
                got = rank.run(method, kind, k, data, str(folder) if method == "File" else None)
                if type(got) is not bytes or got != answer:
                    raise ValueError(kind, method, len(data), k)
                count += 1
    print(count, "byte comparisons passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bin", type=Path)
    check(parser.parse_args().bin)
