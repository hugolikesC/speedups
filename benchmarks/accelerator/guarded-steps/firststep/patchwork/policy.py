"""Compare a guarded capacity increase with the unchanged 0.3.0 release."""
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import capacity_time as study


def render():
    results=study.read(HERE/"policy-times.jsonl")
    def total(turn,i):
        return sum(results[turn,count][i] for count in study.COUNTS)
    ratios=[total(t,0)/total(t,1) for t in (1,2)]
    wins=sum(all(results[t,n][0]>results[t,n][1] for t in (1,2)) for n in study.COUNTS)
    return (f"Across all 17 comparisons the total ratios were {ratios[0]:.4f}× and {ratios[1]:.4f}×. "
            f"Only {wins} of 17 won on both turns.\n\n"
            "| Changes | Released 1 | Trial 1 | Released 2 | Trial 2 | Ratio 1 | Ratio 2 |\n"
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: |\n"+study.table(results))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    value=render()
    if sys.argv[1:]==["verify"]:
        assert value in (HERE/"CAPACITY.md").read_text()
    print(value,end="")
