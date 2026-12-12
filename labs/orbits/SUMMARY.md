# Jump through long integer recurrences

When you repeat an integer calculation thousands of times, the numbers may gain a bit every few rounds. The last steps then cost more than the first. This module keeps most of the work on small integers while preserving the exact final value. In one measured example, 131,072 rounds of multiplying by five, adding three and dividing by four with rounding down took 398.319 ms in an ordinary Python loop and 12.937 ms using an eight-bit lookup table. That was a 30.79× speedup on the measured machine.

## When it applies

The operation must read a low digit, remove that digit, multiply what remains by a fixed integer, then add a correction chosen by the digit. A digit may occupy 1, 2, 4 or 8 bits. The multiplier and corrections may be negative, and signed division rounds down. For example, rounding the result of a fixed-point rescaling can be handled by choosing an offset. You can also supply a table of arbitrary corrections. The multiplier must stay the same across all entries.

The reason jumping works is simple. Two inputs sharing their bottom 64 bits will discard the same first 32 two-bit digits. The higher part cannot change the next digit until those 32 steps are complete. If one input exceeds the other by 4^32 times an integer q, their final difference is exactly q times the multiplier raised to power 32. The code splits the work in half recursively, calculates the lower parts first and restores the contribution of the higher bits in a single multiplication. The smallest pieces use lookups.

## Try it

Run these commands in this directory with Python 3.9 or later. No third-party library, compiler, account or network connection is needed.

```sh
python3 check.py
python3 bench.py --quick
python3 orbit.py 155 32 --full
```

In Python, the following example returns the endpoint and the discarded digits in their original order.

```python
from lowbits import DigitMap

rule = DigitMap.affine(multiplier=5, shift=2, offset=3)
trace = rule.run(17, 6)
assert trace.endpoint == 69
assert list(trace) == [1, 2, 0, 3, 0, 3]
assert rule.advance(17, 6) == 69
```

Use `advance` to skip recording the digits. For a stream of existing bits, `packed.scan` counts runs and finds the highest and lowest cumulative score for any pair of integer weights. You can combine summaries from successive chunks without retaining the underlying data. A specialized example in `orbit.py` also advances `x += x >> 1` and reports exact parity counts and extrema, including their earliest positions.

Trace bytes place the first digit in the lowest bits of the first byte. Keep the step count when saving a trace so that a final partial byte decodes correctly. The API returns exact signed integers, including values larger than a 64-bit integer.

## What the comparisons show

The endpoint benchmarks use direct arithmetic loops, including the efficient shift and add above. At 131,072 steps that loop took 312.984 ms and the eight-bit jump took 9.897 ms, a 31.63× improvement. Requesting the entire trace including counts and extrema gave 29.63× over the same full-output task. Scanning 131,072 existing weighted bits was 8.16× faster than checking the bits individually.

For an input constructed to have only two equal-parity runs in 65,536 steps, jumping once per run was 93.73× faster than literal stepping. That shortcut loses on short mixed inputs. At 4,096 mixed steps it took 1.544 ms versus 0.943 ms directly. The eight-bit block method took 0.174 ms after setup. Small or shrinking states may favor a simple loop.

The sample in [timings.json](timings.json) uses CPython 3.15.3 on arm64 and reports median wall times from three warm batches. Preparing the 256-row table cost 0.22–0.36 ms per map. The larger 16-bit table added 22–26 ms, which may outweigh its benefit. Rerun `python3 bench.py --repeats 3` on your own workload before choosing a table. The checks cover every entry in both parity tables, signed maps, packed scans and full traces.
