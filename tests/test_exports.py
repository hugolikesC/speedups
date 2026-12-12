"""Package import behavior in fresh interpreters, independent of test discovery order."""
from importlib import resources
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from textwrap import dedent
import unittest
from zipfile import ZipFile

import speedups

ROOT = Path(speedups.__file__).resolve().parents[1]
GROUPS = {
    "graph": ("EditGraph", "Graph"),
    "bytepair": ("BytePair",),
    "fixed": ("FixedRows",),
    "snapshots": ("SnapshotEncoder",),
    "tracked": ("TrackedMap", "TrackedStats"),
    "adaptive": ("AdaptiveMap", "MapStats"),
    "queries": ("AdaptiveQuery", "QueryCosts"),
    "race": ("race", "timed_race", "RaceResult", "TimedResult", "WorkLimitExceeded"),
    "flight": ("FlightStats", "SingleFlight"),
    "ranges": ("RangeIndex",),
    "intervals": ("IntervalIndex", "Utilization"),
}


class ExportTests(unittest.TestCase):
    def fresh(self, code, root=ROOT):
        setup = ("import sys\nsys.path.insert(0, sys.argv[1])\n"
                 f"groups = {GROUPS!r}\n"
                 "names = [name for group in groups.values() for name in group]\n")
        run = subprocess.run([sys.executable, "-I", "-S", "-B", "-c", setup + dedent(code), str(root)],
                             text=True, capture_output=True, timeout=30)
        self.assertEqual(run.returncode, 0, run.stderr)

    def test_discovery_and_narrow_imports(self):
        self.fresh(r'''
            before = set(sys.modules)
            import speedups
            assert speedups.__all__ == names
            visible = {n for n in dir(speedups) if not n.startswith("_")}
            assert visible == set(names) | groups.keys()
            assert not any(k.startswith("speedups.") for k in sys.modules)
            assert not hasattr(speedups, "not_an_export")
            from speedups import Graph, EditGraph
            assert {k for k in sys.modules if k.startswith("speedups.")} == {"speedups.graph"}
            assert "json" not in set(sys.modules) - before
            g = Graph()
            x = g.input(7)
            out = g.call(abs, x)
            assert g.compile(out).apply({x: -4}) == (4,)
            assert speedups.graph.EditGraph is EditGraph
            from speedups import FixedRows
            assert FixedRows(("b","a")).encode((1,None)) == b'[["a",null],["b",1]]\n'
            assert speedups.FixedRows is speedups.fixed.FixedRows
            assert not (set(sys.modules) - before) & {"typing", "dataclasses", "inspect", "asyncio"}
        ''')

    def test_star_and_incidental_modules(self):
        self.fresh('''
            from importlib import import_module
            import speedups
            from speedups import bytepair
            assert bytepair is speedups.bytepair
            namespace = {}
            exec("from speedups import *", namespace)
            assert [n for n in namespace if n != "__builtins__"] == names
            for source, members in groups.items():
                impl = import_module("speedups." + source)
                if source != "race":
                    assert getattr(speedups, source) is impl
                for n in members:
                    assert namespace[n] is getattr(impl, n) is vars(speedups)[n]
            assert "speedups.fastrows" not in sys.modules
            from speedups import batched, validated
            assert batched is speedups.batched and validated is speedups.validated
        ''')

    def test_race_order_and_identity(self):
        for start in ("import speedups.race as first", "from speedups import race as first",
                      "from speedups.race import RaceResult", "from speedups import timed_race",
                      "from importlib import import_module; import_module('speedups.race')"):
            with self.subTest(start=start):
                self.fresh(start + "\n" + dedent('''
                    import speedups, pickle
                    from importlib import import_module, reload
                    import speedups.race as alias
                    from speedups import race, RaceResult, WorkLimitExceeded
                    impl = import_module("speedups.race")
                    assert alias is race is speedups.race is impl.race
                    assert globals().get("first", race) is race
                    assert pickle.loads(pickle.dumps(race)) is race
                    def compute():
                        yield
                        return 7
                    result = race({"one": compute})
                    assert type(result) is RaceResult and result.value == 7
                    try:
                        race({"one": compute}, limit=0)
                    except WorkLimitExceeded as error:
                        assert type(error) is impl.WorkLimitExceeded
                    else:
                        raise AssertionError("expected a work limit")
                    assert reload(speedups).race is race
                    speedups.race = impl
                    assert speedups.race is impl
                '''))

    def test_delayed_failure_and_retry(self):
        self.fresh('''
            import speedups
            try:
                from speedups import no_such_export
            except ImportError:
                pass
            else:
                raise AssertionError("unexpected export")
            sys.modules["speedups.flight"] = None
            try:
                speedups.SingleFlight
            except ModuleNotFoundError as error:
                assert error.name == "speedups.flight"
            else:
                raise AssertionError("missing module was hidden")
            del sys.modules["speedups.flight"]
            from speedups import SingleFlight
            assert SingleFlight is speedups.flight.SingleFlight
        ''')

    def test_concurrent_first_access(self):
        self.fresh('''
            from concurrent.futures import ThreadPoolExecutor
            from threading import Barrier
            from importlib import import_module
            import speedups
            requested = ["race", "RaceResult", "SingleFlight", "Graph", "timed_race",
                         "FlightStats", "FixedRows", "race"]
            go = Barrier(len(requested))
            def fetch(key):
                go.wait(timeout=10)
                return getattr(speedups, key)
            with ThreadPoolExecutor(max_workers=len(requested)) as pool:
                objects = list(pool.map(fetch, requested))
            for name, obj in zip(requested, objects):
                source = next(k for k in groups if name in groups[k])
                assert obj is getattr(import_module("speedups." + source), name)
        ''')

    def test_zip_and_module_entry_point(self):
        with TemporaryDirectory() as folder:
            archive = Path(folder).resolve() / "library.zip"
            with ZipFile(archive, "w") as bundle:
                for f in resources.files("speedups").iterdir():
                    if f.name.endswith(".py"):
                        bundle.writestr("speedups/" + f.name, f.read_bytes())
            self.fresh('''
                from speedups.race import race as direct
                from speedups import race, FixedRows
                assert direct is race and FixedRows(()).encode(()) == bytes([91,93,10])
                assert "speedups.flight" not in sys.modules
            ''', archive)
            result = subprocess.run(
                [sys.executable, "-S", "-B", "-Werror", "-m", "speedups.fastrows", "--help"],
                cwd=folder, env=dict(os.environ, PYTHONPATH=str(archive)),
                text=True, capture_output=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("directory", result.stdout)


if __name__ == "__main__":
    unittest.main()
