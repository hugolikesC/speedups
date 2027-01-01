"""Check a built or installed module, including calls made from Python threads."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent


def verify(directory):
    sys.path.insert(0, str(directory))
    import stepfast_native as engine
    from stepfast import StepFast
    assert Path(engine.__file__).resolve().parent == directory
    assert Path(sys.modules["stepfast"].__file__).resolve().parent == directory
    backup = StepFast()
    cases = run_path(str(HERE.parent/"check.py"))
    for interface in (engine, backup):
        cases["check"](interface)
        for sample in ("RING", "MOVE", "MIXED"):
            for ticks in (0, 49, 257, 8191, 100_002):
                rule = cases[sample]
                assert interface.report(rule, -3, ticks) == engine.report(rule.encode(), -3, ticks)
        for obj in (None, 123, [], bytearray(b"hi"), memoryview(b"hi")):
            cases["rejects"](TypeError, interface.run, obj, 1, 1)
        for raw in (b"", b"a"*131073, b"x\0x", b"\x80"):
            cases["rejects"](ValueError, interface.report, raw, 1, 1)
        for seed in (2**1000, -2**1000):
            cases["rejects"](ValueError, interface.report, cases["MOVE"], seed, 1)
        cases["rejects"](TypeError, interface.run, cases["MOVE"], 1)
        cases["rejects"](TypeError, interface.run, cases["MOVE"], 1, 1, 1)
    print("Both first-call interfaces passed on CPython", sys.version.split()[0])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    verify(cli.parse_args().directory.resolve())
