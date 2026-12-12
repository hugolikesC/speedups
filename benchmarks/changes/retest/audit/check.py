"""Run generated cases on one or more local candidate files. Python 3.10+."""
import argparse
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

from audit import REGRESSIONS, audit, regression


def _load(target):
    path, _, function = target.partition("::")
    name = "_local_edit_method_" + str(len(sys.modules))
    spec = spec_from_file_location(name, Path(path).resolve())
    if spec is None or spec.loader is None:
        raise ValueError("expected a Python source file")
    module = module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return getattr(module, function or "run")


def _plain(evaluate, initial, frames):
    state = initial.copy()
    for changes, ids in frames:
        state.update(changes)
        yield [evaluate(q, state.get) for q in ids]


def _selftest():
    audit(_plain)

    def ahead(fn, initial, frames):
        return _plain(fn, initial, list(frames))

    def alias(fn, initial, frames):
        out = []
        for result in _plain(fn, initial, frames):
            out[:] = result
            yield out

    def late(fn, initial, frames):
        state = initial.copy()
        for changes, ids in frames:
            yield [fn(q, state.get) for q in ids]
            state.update(changes)

    def wrong_type(fn, initial, frames):
        for result in _plain(fn, initial, frames):
            yield [False if x == 0 else x for x in result]

    for method in (ahead, alias, late, wrong_type):
        try:
            regression(method, "nonempty")
        except AssertionError:
            continue
        raise AssertionError("missed negative control " + method.__name__)
    print("Passed direct evaluation and detected all four negative controls")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("targets", nargs="*", help="source.py or source.py::function")
    parser.add_argument("--legacy", help="reproduce both original E failures")
    args = parser.parse_args()
    _selftest()
    for target in args.targets:
        report = audit(_load(target))
        print(target, "passed", report)
    if args.legacy:
        fn = _load(args.legacy)
        wanted = {"nonempty": "nonempty[3] slot 0: got 0, expected 9",
                  "duplicates": "duplicates[5] slot 0: got 12, expected 13"}
        for name in REGRESSIONS:
            try:
                regression(fn, name)
            except AssertionError as exc:
                if str(exc) != wanted[name]:
                    raise
                print("Reproduced", exc)
            else:
                raise AssertionError("expected stale result for " + name)


if __name__ == "__main__":
    main()
