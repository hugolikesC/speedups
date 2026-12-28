"""Full-reply comparisons on two visible streams and deterministic edges."""

from importlib.util import module_from_spec, spec_from_file_location
import sys

from improved import improved


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def values(n, base, bias):
    return tuple((i * i * 3 + 11 * i + 7) % base - bias for i in range(n))


def patch(width, height, w, h):
    image = bytes((23 * i + i // 3) % 256 for i in range(width * height))
    pattern = bytes((255 - 13 * i) % 256 for i in range(w * h))
    return "patch", width, image, w, pattern


def edges():
    yield "empty", ("cost", (), (), ())
    yield "empty cycle", ("cost", (-3, 4), (), (2, 0, 1))
    yield "empty starts", ("cost", (5,), (-7,), ())
    yield "one", ("cost", (-1, 5, 2), (0, 2), (1, 1, 1))
    yield "tiny repeated", ("cost", (8, -2, 3, 4), (4, -1), (2, 0, 2, 1, 0))
    yield "distant repeats", ("cost", values(2100, 19, 8), values(40, 7, 6),
                               (2060, 0, 2, 0) * 25)
    for i, (base, bias) in enumerate(((3, 1), (3, 0), (9, 4), (59, 20),
                                     (269, 119), (1201, 640), (100003, 41078))):
        yield f"field {i}", ("cost", values(116, base, bias),
                             values(40, base, bias), tuple(range(77)))
    for j, v in enumerate((5, -7, 0)):
        yield f"flat {j}", ("cost", values(217, 83, 45), (v,) * 72, tuple(range(146)))
    yield "flat left", ("cost", (-9,) * 151, values(64, 23, 9), tuple(range(88)))
    yield "large origin", ("cost", values(200, 81, -(1 << 89)),
                           values(80, 17, 9), tuple(range(121)))
    yield "two large origins", ("cost", values(313, 251, 1 << 95),
                                values(129, 97, -(1 << 78)), tuple(range(183, 0, -2)))
    yield "wide spread", ("cost", ((1 << 90), -(1 << 87), 11) * 70,
                          values(75, 17, 9), tuple(range(110)))
    yield "negative cycle", ("cost", values(189, 51, 0), values(72, 39, 1 << 75),
                             tuple(range(118)))
    yield "balanced borrow", ("cost", (-1,) * 127 + (1,), (1,) * 62 + (-1,),
                              tuple(range(66)))
    yield "short final panel", ("cost", values(2080, 19, 9), values(2048, 23, 11),
                                tuple(range(33)))
    yield "strided", ("cost", values(1013, 17, 8), values(509, 13, 6),
                      tuple(range(0, 505, 8)))
    yield "one off-grid request", ("cost", values(1013, 17, 8), values(509, 13, 6),
                                  tuple(range(0, 505, 8)) + (7,))
    yield "lanes and panels", ("cost", values(1921, 65, 32), values(1763, 47, 22),
                               (149, 5, 29) + tuple(range(149, 4, -3)))
    yield "permuted crop", ("cost", values(830, 129, 5), values(109, 17, 7),
                            tuple(range(566, 369, -1)) + (370, 370))
    yield "wide gap", ("journey", (0, 9, 2441, 2441), (0, 1, 7))
    yield "delayed", ("journey", (900, 901, 904, 901), (700, 706, 709))
    yield "lattice", ("journey", tuple(100 + 32 * (i % 47) for i in range(96)),
                      tuple(15 + 32 * (i % 37) for i in range(96)))
    yield "isolated", ("journey", (75,) * 4, (300,) * 7)
    yield "coincident", ("journey", (1,) * 260, (2,) * 256)
    yield "unequal", ("journey", (0, 2, 0), (0, 2, 1, 4, 7))
    yield "mass bound", ("journey", tuple(range(31)) * 9, tuple(range(21)) * 12)
    for dims in ((1, 1, 1, 1), (7, 6, 7, 6), (17, 1, 3, 1), (5, 8, 1, 1),
                 (8, 13, 8, 2), (19, 25, 11, 25), (16, 12, 5, 4),
                 (48, 20, 1, 11), (7, 77, 1, 64), (29, 36, 27, 35),
                 (37, 30, 30, 10), (11, 21, 2, 18), (2, 8, 1, 3)):
        yield f"rectangle {dims}", patch(*dims)
    yield "max residual", ("patch", 25, bytes(25 * 23), 16, b"\xff" * 256)
    yield "max cancellation", ("patch", 25, b"\xff" * (25 * 23), 17, b"\xff" * 272)
    yield "near cancellation", ("patch", 25, b"\xff" * (25 * 23), 17,
                                b"\xff" * 271 + b"\xfe")
    yield "all levels", ("patch", 16, bytes(range(256)), 4, bytes(range(12)))
    yield "flat center", ("patch", 16, bytes(range(256)), 9, b"\x7f" * 36)
    yield "level lookup", ("patch", 16, bytes(range(256)), 1, b"\x90")


def main(trial_path, competitor_path):
    trial = load("trial", trial_path)
    rival = load("competitor", competitor_path)
    methods = (trial.direct, trial.strong, trial.optimized, rival.competitor, improved)
    saved = []
    failures = []
    counts = {}
    for seed in (1, 2):
        for name, data in trial.cases(seed).items():
            counts[f"seed {seed} {name}"] = data
    counts.update(edges())
    totals = {}
    for label, payload in counts.items():
        expected = None
        for method in methods:
            try:
                answer = method(payload)
                if type(answer) is not tuple or any(type(x) is not int for x in answer):
                    raise AssertionError("wrong reply types")
                if method is trial.direct:
                    expected = answer
                    calls, values_out = totals.get(payload[0], (0, 0))
                    totals[payload[0]] = (calls + 1, values_out + len(answer))
                elif expected is None or answer != expected:
                    raise AssertionError("different complete reply")
                saved.append((label, method.__name__, answer, expected))
            except Exception as exc:
                failures.append((label, method.__name__, repr(exc)))
    for label, method, answer, expected in saved:
        if answer != expected:
            failures.append((label, method, "saved reply changed"))
    print(len(counts), "jobs per method,", len(methods), "methods,", len(saved), "saved")
    print("jobs and returned integers per method", totals)
    if failures:
        for failure in failures:
            print("FAIL", failure)
        raise SystemExit(1)
    print("PASS")


if __name__ == "__main__":
    main(*sys.argv[1:])
