"""One batch in an isolated Python process. Usage: python3 -IBS run.py CODE FILE."""
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
import wire


def main(code, path):
    with open(path, "rb") as src:
        raw = src.read(3 * 1024 * 1024 + 1)
    kind, data, requests = wire.decode(raw)
    if code == "direct":
        from direct import SOLVE
        solve = SOLVE[kind]
    else:
        if not (1 <= len(code) <= 2 and code.isascii() and code.isalpha() and code.isupper()):
            raise ValueError("expected direct or a candidate code")
        sys.path.insert(0, os.path.join(ROOT, "algorithms", kind, code))
        from candidate import solve
    sys.stdout.buffer.write(wire.output(kind, solve(data, requests)))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: run.py CODE FILE")
    main(*sys.argv[1:])
