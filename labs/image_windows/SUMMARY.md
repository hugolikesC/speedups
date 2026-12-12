# Minimum and maximum filters for wide image windows

A rectangular minimum filter finds the darkest sample under a moving window. A maximum filter finds the brightest. Together they also give the local range, which is useful for measuring contrast or finding peaks on a grid. This module returns both values exactly. It works directly on numbers or bytes and needs no image files, image codec or external Python package.

The largest benchmark used a 384×640 buffer and a 63×63 window. A C loop that visited every pixel in every window took 180.707 ms. A much stronger C baseline processed rows and columns separately in 1.245 ms. The fastest variant here took 0.109 ms, **11.44× faster than the separable baseline**. These are warm median wall times from one machine. The setup cost matters if you plan to process only one buffer.

## Which method fits your data?

Use `extrema` in [windows.py](windows.py) for ordinary rows of numbers. It accepts large signed integers and ordered floating-point samples, and rejects NaN. The streaming version, `iter_extrema`, releases each output row when enough input has arrived. Both use queues to keep only useful candidates. Once a lower value arrives, an earlier higher value cannot be the minimum of any later window containing both. Each position enters and leaves its queue at most once.

For tightly packed unsigned bytes, `packed_u8` needs only Python. It places each value and its complement in separate fields of a large integer. A spare bit in each field stops arithmetic from borrowing across neighboring samples. A single integer operation can then compare many pixels at once. Repeated shifts combine nearby windows, doubling their span until the requested size is reached. Tiles limit the number of rows held in each large integer.

For repeated byte-buffer work, [native.py](native.py) provides an optional C backend. Its block scan precomputes extrema from each end of a block. A crossing window needs one suffix and one prefix. The `doubling` variant uses independent horizontal comparisons that a compiler can process in parallel, then the same vertical block scan. It took 0.109 ms on the largest case above, versus 0.535 ms for the block scan alone.

## Try it with Python 3.9 or later

From this directory, run the checks and a short benchmark.

```sh
python3 check.py --native off
python3 bench.py --quick --native off
```

Here is a complete small example.

```python
from windows import extrema

a = [[7, 2, 1], [4, 6, 8], [9, 3, 5]]
low, high = extrema(a, 2, 2)
assert low == [[2, 1], [3, 3]]
assert high == [[7, 8], [9, 8]]
```

Window dimensions are height then width. The default returns only complete windows. The row interface also offers repeated-edge or constant padding and an adjustable anchor for even sizes. Both byte-buffer accelerators require complete windows and a single unsigned byte per sample.

## Setup and tradeoffs

On macOS or Linux with a C99 compiler, run `python3 check.py --native required` and `python3 bench.py --native required --repeats 3`. The [recorded timings](timings.json) are from CPython 3.15.3 on arm64. Compilation took 258.9 ms and loading took another 223.3 ms. For the large 63×63 case, packed Python took 37.043 ms on its first call. Including a fresh build and load, native acceleration would recover the setup cost after about 13 calls at the measured warm rates.

On a smaller 120×192 input with 63×63 windows, packed Python took 1.781 ms, versus 12.637 ms with streaming queues and 29.181 ms with separate byte-slice reductions. For 3×3 windows the queue method lost to direct Python. For 15×15 the native block method lost to the separable C baseline. Measure both setup and repeated calls on your own inputs.

The differential checks cover 1,738 valid rectangles and 386 padded cases, including single rows, single columns, repeated values, uneven tile boundaries and windows larger than the input. Every benchmark checks both output planes for exact equality outside the timed loop.
