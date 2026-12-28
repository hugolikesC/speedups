"""Only generated values, the public base class and temporary artificial faults."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from itertools import product
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit as a
import corpus
import oracle as o
from corpus import need
from reduce_case import category


def reject(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError("expected rejection")


def laws():
    values = o.atoms()
    for law in o.LAWS:
        spec = dict(law=law, salt=1, states=4, items=[0]*16)
        scan, join, empty = o.callbacks(spec, 0)
        for length in (1, 2, 3, 4):
            for numbers in product((0, 1, 2, 9), repeat=length):
                piece = tuple(values[n] for n in numbers)
                state, tokens = 2, []
                for i, x in enumerate(numbers, 3):
                    state, token = o.step(x, i, state, 4, 1)
                    tokens.append(token)
                expected = state, o.from_tokens(law, tokens)
                for i in range(length+1):
                    mid, u = scan(piece[:i], 3, 2) if i else (2, empty)
                    end, v = scan(piece[i:], 3+i, mid) if i < length else (mid, empty)
                    need(not a.mismatch((end, join(u, v)), expected, law), "split law")


def powers():
    # Resolve the same large repeats by binary powers, independently of cycle shortening.
    for law, s in product(o.LAWS, (1, 2, 5, 17)):
        scan, join, empty = o.callbacks(dict(law=law, salt=3, states=s, items=[1]*8), 0)
        for code, item in enumerate(o.atoms()):
            levels = [[scan((item,), 6, j) for j in range(s)]]
            for _ in range(62):
                previous = levels[-1]
                levels.append([(previous[j][0], join(x, previous[j][1])) for j, x in previous])
            for count in (0, 1, 2, 6, 7, 8, 31, 255, 4099, 1 << 62, o.MAX):
                state, summary = s-1, empty
                for i in range(count.bit_length()):
                    if count >> i & 1:
                        state, part = levels[i][state]
                        summary = join(summary, part)
                expected = o.repeated(law, code, 6, count, s-1, s, 3)
                need(not a.mismatch((state, summary), expected, law), "cycle oracle")


def validation():
    original = dict(law="bands", salt=1, states=2, width=1, lanes=1, items=[2, 7], ops=[])
    for bad in ([1, "clear"], [0, "edit", [[1, 12]]], [0, "query", 2, 1],
                [0, "query", 0, 2, True], [0, "query", 0, 3], [0, "repeat", 2, 0],
                [0, "repeat", 1, o.MAX+1], [0, "repeat", 0, -1], [0, "unknown"]):
        reject(corpus.validate, dict(original, ops=[bad]))
    for name, value in (("width", 0), ("states", 0), ("lanes", 3), ("items", [False])):
        reject(corpus.validate, dict(original, **{name: value}))


GOOD = "def make(base, *args, **kw):\n    return base(*args, **kw)\n"
STALE = """
def make(base, *args, **kwargs):
    class Bad(base):
        def replace(self, edits):
            return None
    return Bad(*args, **kwargs)
"""
BAD_STATE = """
def make(base, *args, **kwargs):
    class Bad(base):
        def repeat(self, index, count, state=0):
            end, summary = super().repeat(index, count, state)
            return (bool(end), summary) if count == (1 << 63)-1 else (end, summary)
    return Bad(*args, **kwargs)
"""


def examples(base):
    def command(*args):
        with patch.object(sys, "argv", ["audit.py", *map(str, args)]), redirect_stdout(StringIO()):
            a.main()

    with TemporaryDirectory() as temp:
        folder = Path(temp)
        for letter, text in (("A", GOOD), ("B", STALE), ("C", BAD_STATE), ("D", "raise ValueError()")):
            directory = folder / letter
            directory.mkdir()
            (directory / "candidate.py").write_text(text, encoding="ascii")
        report = folder / "synthetic.json"
        command("--all", "--held-directory", folder, "--out", report)
        data = a.json.loads(report.read_bytes())
        entries = data["record"]["entries"]
        need(len(entries) == 99 and entries["A"]["status"] == "passed"
             and entries["D"]["status"] == "import error" and entries["CU"]["status"] == "missing")
        for tag in ("B", "C"):
            saved = entries[tag]
            need(saved["status"] == "counterexample" and saved["one_operation_minimal"])
            case = saved["case"]
            need(len(case["ops"]) < saved["original_ops"], "reduction")
            command("--replay", report, "--held-directory", folder, "--code", tag)
            command("--replay", report, "--code", tag, "--replacement",
                    "--source", folder / "A" / "candidate.py")
            source = folder / tag / "candidate.py"
            wrong = deepcopy(saved)
            wrong["issue"]["at"] += 1
            reject(a.replay, wrong, source, base)
            fresh = a.load(source.read_bytes(), source, base)
            for i in range(len(case["ops"])):
                probe = deepcopy(case)
                probe["ops"].pop(i)
                failure = a.evaluate(fresh, probe)
                need(failure is None or category(failure) != category(saved["issue"]))
        need(entries["C"]["issue"]["kind"] == "outgoing state")
        reject(command, "--replay", report, "--code", "B", "--source", folder / "A" / "candidate.py")
        data["record"]["cases"] = -1
        report.write_bytes(a.wire(data))
        reject(command, "--replay", report, "--held-directory", folder, "--code", "B")
        single = folder / "single.json"
        command("--single", folder / "B" / "candidate.py", "--out", single)
        command("--replay", single, "--source", folder / "B" / "candidate.py")
        return a.digest(a.wire(entries))


if __name__ == "__main__":
    laws()
    powers()
    validation()
    path = HERE.parent.parent / "interval.py"
    base = a.module(compile(path.read_bytes(), str(path), "exec"), "_mock_base").Interval
    print("Laws, cycles, base, artificial failures and minimal replay passed", examples(base))
