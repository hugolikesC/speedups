"""Import scope and public diagnostics for the first-use accelerator."""
from pathlib import Path
import subprocess
import sys
from textwrap import dedent
import unittest

import speedups


class LazyStatsTests(unittest.TestCase):
    def fresh(self, snippet):
        folder = Path(speedups.__file__).resolve().parents[1]
        setup = "import sys\nsys.path.insert(0, sys.argv[1])\n"
        result = subprocess.run(
            [sys.executable, "-I", "-B", "-S", "-c", setup + dedent(snippet), str(folder)],
            capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_no_typing_needed_for_plain_and_integer_work(self):
        self.fresh("""
            before = set(sys.modules)
            from speedups.accelerator import Accelerator
            import speedups.accelerator as a
            assert "BatchStats" in dir(a) and "BatchStats" not in vars(a)
            engine = Accelerator()
            q = engine.map(abs).then(abs)
            assert q((-3, 8, -3)) == (3, 8, 3)
            assert q.streams(integers=True)(((-3, 8),)) == ((3, 8),)
            assert engine.first_integers(abs, abs, ((), (((), (1, -2)),))) == ((1, 2),)
            integer = q.as_integers()
            assert integer((-1, -1)) == (1, 1)
            import speedups._integers as i
            assert "IntegerStats" in dir(i) and "IntegerStats" not in vars(i)
            assert "typing" not in set(sys.modules) - before
            assert q.stats is q.stats and type(q.stats) is a.BatchStats
            assert integer.stats is integer.stats and type(integer.stats) is i.IntegerStats
        """)

    def test_public_types_and_annotations(self):
        self.fresh("""
            import pickle, typing
            import speedups.accelerator as a
            import speedups._integers as i
            hints = typing.get_type_hints(a.Program.stats.fget)
            assert hints == {"return": a.BatchStats}
            for mod, cls in ((a, a.BatchStats), (i, i.IntegerStats)):
                assert cls.__module__ == mod.__name__
                assert cls.__name__ == cls.__qualname__
                namespace = {}
                exec("from " + mod.__name__ + " import *", namespace)
                assert namespace[cls.__name__] is cls
                annotations = {n: str if n == "strategy" else int for n in cls._fields}
                assert typing.get_type_hints(cls) == annotations
                assert cls.__new__.__annotations__ == cls.__annotations__
                obj = cls()
                assert obj._asdict() == cls._field_defaults
                assert cls._make(obj) == obj == cls(**obj._asdict())
                assert obj._replace(inputs=7).inputs == 7
                assert repr(obj).startswith(cls.__name__ + "(inputs=0")
                assert pickle.loads(pickle.dumps(cls)) is cls
                assert type(pickle.loads(pickle.dumps(obj))) is cls
        """)

    def test_existing_pickle_before_stats_import(self):
        self.fresh(r"""
            import pickle
            for module, name in (("accelerator", "BatchStats"), ("_integers", "IntegerStats")):
                ref = f"cspeedups.{module}\n{name}\n.".encode("ascii")
                cls = pickle.loads(ref)
                assert cls is getattr(sys.modules["speedups." + module], name)
                assert cls().strategy == "empty"
        """)

    def test_concurrent_first_readers(self):
        self.fresh("""
            from concurrent.futures import ThreadPoolExecutor
            from threading import Barrier
            import speedups.accelerator as a
            import speedups._integers as i
            gate = Barrier(6)
            def read(index):
                gate.wait(timeout=10)
                return (a.BatchStats, i.IntegerStats) if index % 2 else (i.IntegerStats, a.BatchStats)
            with ThreadPoolExecutor(6) as pool:
                pairs = list(pool.map(read, range(6)))
            for index, pair in enumerate(pairs):
                assert set(pair) == {a.BatchStats, i.IntegerStats}
        """)

    def test_counters_survive_errors_and_do_not_affect_routing(self):
        from speedups.accelerator import Accelerator

        def cost(value):
            if value < 0:
                raise ValueError("negative")
            return value

        for verify in (False, True):
            engine = Accelerator(verify=verify)
            for program in (engine.map(cost), engine.integers(cost, abs)):
                self.assertEqual(program.stats.strategy, "empty")
                batch = tuple(range(96))
                self.assertEqual(program(batch), batch)
                saved = program.stats
                with self.assertRaises(ValueError):
                    program((-1,))
                self.assertIs(program.stats, saved)
                self.assertEqual(program(batch), batch)
                self.assertEqual(saved.inputs, 96)
                program.clear()
                self.assertEqual(program.stats.strategy, "empty")
                self.assertEqual(saved.inputs, 96)


if __name__ == "__main__":
    unittest.main()
