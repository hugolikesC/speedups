# Filtering waveforms, service notes and printed stripes

[The generator](cases.py) returns three synthetic batches. Each has three Boolean tests. A row matches when all three pass. The result must contain the original matching objects in input order, including distinct objects with identical content.

~~~python
from cases import cases

for name, (a, b, c), rows in cases(25017):
    selected = [row for row in rows if a(row) and b(row) and c(row)]
    print(name, len(rows), len(selected))
~~~

## What each batch tests

**`g-frames`** has 896 unhashable byte arrays. They represent unsigned 8-bit samples of triangle waves at 8 kHz with varying amplitude, phase, period and duration. Test A requires a mean absolute step of at least eight between adjacent samples. B rejects frames containing 0 or 255. C requires 160 samples, or 20 ms. Checking length first can avoid most of the sample scans.

**`g-notes`** has 2,048 space-delimited service notes. A looks for the whole word `battery` and B for `temperature`. C requires at least 27 distinct words. Two sources arrive in sequence, each with its own word frequencies and a separate copy of a standard note. At seed 25017 each keyword appears in 1,071 notes overall. The first half has 172 battery matches and 893 temperature matches. The second half has 899 and 178. Aggregate counts hide the change in which test rejects more rows.

**`g-labels`** has 320 grayscale crops of 64 by 24 pixels. All pass, so every order needs **960 calls**. A checks mean brightness from 140 to 215. B requires one eighth to three eighths of the pixels below 112. C requires at least 12 horizontal steps of 96 or more on each of three scanlines.

Eight stripes are each 16 pixels high and two to four pixels wide. This gives 256 to 512 dark pixels out of 1,536. Ink levels of 24–55 and paper levels of 208–239 keep the mean between 146⅔ and 208⅓. Each sampled line crosses 16 boundaries with contrast of at least 153. The image tests measure these properties only.

## Verify and reproduce

Use Python 3.10 or later with the standard library.

~~~sh
python3 -B check.py
python3 -B check.py --seed 25017 --bench
~~~

[The checker](check.py) reconstructs the content tests independently, checks repeatability and verifies identity, order and unchanged inputs for all six fixed orders. Nine additional controls each fail exactly one test, including the three image tests. Controls are excluded from the measurements.

The table shows one run in median process CPU milliseconds over six balanced rounds. Each timed comprehension receives fresh data and includes output construction. Generating all three batches took 26.61 ms elapsed in a separate observation. The three batches retained 80 frames, 269 notes and 320 labels. The total is the median of the per-round sums.

| Order | Frames | Notes | Labels | Total |
|---|---|---|---|---|
| ABC | 7.196 | 1.936 | 5.320 | 15.098 |
| ACB | 7.215 | 4.582 | 5.105 | 17.090 |
| BAC | 4.915 | 1.853 | 4.993 | 11.726 |
| BCA | 0.976 | 4.467 | 5.132 | 10.778 |
| CAB | 1.278 | 7.566 | 5.031 | 13.793 |
| CBA | 0.938 | 7.736 | 5.270 | 14.251 |

For frames, CBA made 1,210 calls and CAB made 1,197. CBA ran faster here because it needed only 132 variation scans against 182 for CAB. Timing varies with the interpreter, seed and system load. The label timings illustrate variation even when every order performs the same work.
