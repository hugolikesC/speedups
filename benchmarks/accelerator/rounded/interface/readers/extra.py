"""A second check on the selected reader using targeted arithmetic variants."""
from pathlib import Path
import runpy
import sys
import warnings

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from measure import NAMES, read, readers, valid_shape, translate


def extra(key="BQ"):
    if not __debug__:
        raise RuntimeError("enable assertions")
    accepted = declined = rejected = 0
    candidate = readers()[key]
    for name in NAMES:
        jobs = runpy.run_path(str(HERE/"grammar"/name/"grammar.py"))["examples"]()
        assert len(jobs) == 24, name
        for i, (text, params) in enumerate(jobs):
            saved = params.copy()
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", SyntaxWarning)
                try:
                    want = read(text, params)
                except (ValueError, TypeError):
                    want = None
                try:
                    got = translate(candidate, text, params)
                except (ValueError, TypeError):
                    got = None
            assert params == saved
            assert got == want, (name, i, text, params, got, want)
            if want is None:
                rejected += 1
            elif candidate(text.strip(" "), params) is None:
                declined += 1
            else:
                assert valid_shape(got)
                accepted += 1
    return accepted, declined, rejected


if __name__ == "__main__":
    a, d, r = extra()
    print(a, "direct translations,", d, "valid fallbacks,", r, "rejections")
