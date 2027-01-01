"""Check all three interfaces against simple independent answers, once per call."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import firststep


def show(label, observation, expected, n):
    result, route, work = observation
    if type(result) is not type(expected) or result != expected or sum(work[:4]) != n:
        raise ValueError((label, result, expected, route, work))
    print(label, result, "route", route, "work", work)


if __name__ == "__main__":
    count = 1_000_000
    feed = b"abbaabbb-a" * 100_000
    show("fees", firststep.report((HERE/"fees.py").read_bytes(), "fee", count, 7),
         100*7 + (count-100)*10, count)
    show("marks", firststep.report((HERE/"marks.py").read_bytes(), "records", feed, ord("b")),
         (500_000, 200_000), len(feed))
    show("position", firststep.step_report((HERE/"position.py").read_bytes(), 1, count),
         (count*count, 2*count+1), count)
