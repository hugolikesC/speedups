"""Check application-specific solvers and the typed forms of the query examples."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import model


def check():
    if not __debug__:
        raise RuntimeError("enable assertions")
    count = 0
    for j, key in enumerate(model.NAMES):
        source = model.load("forms", key)
        matched = model.load("transfer", key)
        specialized = model.load("specialists", key).solve
        for seed in (0, 1, 3, 912865 + j, 2**63):
            for n in (0, 1, 2, 8, 31, 83, 711, 4265, 200000, 10**15-1, 10**15):
                args = matched.generate(seed, n)
                model.validate(*args)
                want = model.oracle(*args)
                got = specialized(*args)
                assert type(got) is int and got == want, (key, args, want, got)
                if n <= 4265:
                    assert matched.direct(*args) == want, (key, args)
                params = source.generate(seed, n)
                assert type(params) is dict and params == source.generate(seed, n)
                typed = source.typed(params)
                model.validate(*typed)
                assert typed[0] == n
                if n <= 4265:
                    assert source.direct(params) == model.oracle(*typed), (key, typed)
                count += 1
    print("Verified", count, "specialized answers and query inputs")


if __name__ == "__main__":
    check()
