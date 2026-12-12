# Choosing an implementation from real calls

Suppose a service repeatedly needs the smallest few values in a list. A heap can help when only eight values are wanted. Sorting everything can win when the caller asks for hundreds. Which method should the service use if the mix keeps changing?

This lab lets a program learn from the time it already spends answering requests. Give it two or more interchangeable functions. Every request goes to just one of them, and that answer goes back to the caller. The selector never runs a second copy to find out what might have happened. It needs no predicted costs or training data.

## How it learns

Each implementation gets one live request in turn. The quickest becomes the first choice. The selector keeps a moving estimate of that method’s duration and occasionally gives another method a fresh request. More expensive alternatives usually wait longer for another turn. A challenger has to beat the estimate by more than one eighth to take over.

If two successive calls take at least twice as long as expected, the selector brings the next trials forward. This lets it react to a change without treating every isolated delay as a new trend. After the initial round it allows at most one trial per eight calls in a retained group. That limits how often it experiments. A single expensive experiment can still dominate total time.

A small piece of information can improve the decision. The caller can group requests by how many answers they ask for. Each group then learns its own preference. When small and large requests arrive in random order, the duration of the previous call alone may be a poor guide.

## What happened

One experiment mixed requests for the smallest 8 or 384 values out of 1,536 integers. For 256 shuffled requests, always sorting took 26.76 milliseconds and always using a heap took 30.43. The selector with one shared history took 26.76. Grouping by the number requested brought it to 17.83, about 1.50 times as fast as the best fixed choice. A comparison given advance timings for every individual request took 17.13.

With those same requests in four long phases, even a shared history helped. It took 17.33 milliseconds against 25.32 for the fastest fixed method. The grouped version took 16.98. A second run with another input seed and Python version showed how variable this can be. Its grouped advantage in phases fell to about 1.02 times, while shuffled requests still gained about 1.60 times.

The other operations show the limits. For shuffled timestamp lookups, choosing between binary search and a moving cursor reduced 33.04 milliseconds to 30.11. On membership checks, a fixed strategy took 3.76 against 3.93 for grouping. For a search through log pages, one compiled pattern took 5.14 against 5.98. On steady workloads the best fixed method generally won. Measuring time and routing work have real costs.

## How to check

From this folder with Python 3.10 or newer, run

```sh
python3 -B check.py
python3 -B bench.py --quick
python3 -B bench.py --seed 271828 --rounds 5
python3 -B overhead.py
```

The main numbers are medians of five shuffled rounds on one arm64 machine with CPython 3.13.18. Every timed replay starts with empty histories. The comparison with advance knowledge uses separate profiling passes. Only the benchmark repeats requests across methods. The selector never sees those measurements.

In identity tests, timing and selection added about 738 nanoseconds per call in the first runtime. This can consume much of the available benefit for short calls. The raw.json file preserves individual trials, including the slower cases.

Use this when several correct methods trade places regularly and the calls are long enough to pay for measurement. First compare their answers on your own inputs. A wrong result, a side effect or a slow outgoing request cannot be undone by a later timing decision. A dormant method can also improve silently. The selector has to try it again before it can notice.