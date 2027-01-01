"""Validate both commands against separately constructed boundary inputs."""
from argparse import ArgumentParser
import json
from pathlib import Path
from subprocess import PIPE, run
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from corpus import ROOT
from reference import model, read, reference


def tree(e):
    return tuple(map(tree, e)) if type(e) is list else e


def examples():
    for team in model.NAMES:
        rows = read(HERE / "edge" / team / "cases.py").cases()
        assert len(rows) == len({row[0] for row in rows}) == 6, team
        for i, (label, data, answer) in enumerate(rows):
            assert type(data) is bytes and len(data) <= 65536, (team, label, len(data))
            payload = json.loads(data)
            if i < 4:
                assert type(answer) is int and reference(*tree(payload)) == answer, (team, label, answer)
            else:
                assert answer is None
            yield team, label, data, answer


def check(original, updated):
    good = bad = 0
    for team, label, data, answer in examples():
        for command in (original, updated):
            r = run([str(command)], input=data, stdout=PIPE, stderr=PIPE, timeout=15)
            if answer is None:
                assert r.returncode == 2 and not r.stdout and r.stderr, (team, label, command.name, r)
            else:
                assert not r.returncode and not r.stderr and r.stdout == f"{answer}\n".encode("ascii"), (team, label, command.name, r)
        if answer is not None:
            good += 1
        else:
            bad += 1
            # Canonicalize the JSON layout so the intended invalid field,
            # rather than a newline in the formatting, determines rejection.
            line = json.dumps(json.loads(data), separators=(",", ":")).encode("ascii")
            r = run([str(updated), "--batch"], input=b'[1,3]\n' + line + b'\n[2,7]\n',
                    stdout=PIPE, stderr=PIPE, timeout=15)
            assert r.returncode == 2 and not r.stdout and b"line 2:" in r.stderr, (team, label, r)
    assert good == 96 and bad == 48
    print("Verified 96 answers and 48 rejections on each program and 48 failed batches")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = ArgumentParser(description=__doc__)
    p.add_argument("original", type=Path)
    p.add_argument("updated", type=Path)
    args = p.parse_args()
    check(args.original.resolve(strict=True), args.updated.resolve(strict=True))
