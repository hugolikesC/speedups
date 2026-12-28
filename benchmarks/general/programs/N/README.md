# Sum rounded schedules without visiting every tick

A print estimator needs a pixel count for each face in a strip. A storage planner needs the space used by separately allocated file versions. Both can jump over long stretches of rounding decisions when their inputs describe linear changes.

`trial.py` is self-contained and uses Python 3.10 or later. Run `python3 -B check.py` from this directory for independent replay, boundary tests and work counts.

```python
from trial import direct, strong, optimized

job = ("storage", (64, 0), ((30, 13), (3, -20)))
expected = ((390, 111, 1059), (330, 18, 102))
assert direct(job) == strong(job) == optimized(job) == expected
```

The first 30 snapshots grow by 13 bytes each. Their logical sizes sum to 6,045 bytes. They occupy 111 blocks of 64 bytes, leaving 1,059 bytes unused. The next three snapshots shrink from the previous final size.

## Inputs and answers

`cases(seed)` supplies four example jobs. Each job is a tuple of operation, settings and ordered records. The answer is a tuple with one complete entry per record. All quantities are integers. Counts can be zero. The caller supplies valid dimensions, coordinates and sizes.

| Operation | Settings | Record | Answer per record |
| --- | --- | --- | --- |
| `raster` | `(low, high)` rows | `(top, bottom, left, right, end_left, end_right)` | Pixel centers covered by this trapezoid in the row window |
| `storage` | `(block_bytes, initial_size)` | `(versions, size_change)` | Final size, total allocated blocks, total slack bytes |
| `shutter` | `(period, initial_phase)` | `(samples, spacing, opening, width)` | Samples in the pulse, next phase |
| `dimmer` | Initial brightness | `(duration, target, shown)` | Level after the cue, sum of displayed levels |

Rows and horizontal spans include their lower boundary and exclude the upper one. The two straight edges have ordered endpoints at the top and bottom of a positive-height face. At each row center, subtract the first pixel index on or after the left edge from the corresponding right index. Faces are counted independently.

Storage applies each change before taking a snapshot, rounds each nonnegative size up to whole blocks and carries the size forward. The shutter samples before advancing modulo its period. For `0 <= width <= period`, a phase offset `x` from opening is inside the pulse exactly when `x//period - (x-width)//period` is one. Pulses may wrap. In a fade of positive duration, the displayed levels are the floors of the linear interpolation at indices zero through `shown-1`. An interrupt starts the next cue from the rounded level at index `shown`, where `0 <= shown <= duration`.

## One common reduction

Each adapter asks for one or two sums of the form

```
F(n,m,a,b) = sum((a*i+b)//m for i in range(n))
```

`floor_total` accepts either sign for `a` and `b`, with `n >= 0` and `m > 0`. The direct method runs this sum with lazy `range`, `map` and integer division. Both alternatives use the same scan for at most eight terms or a constant input.

For longer runs let `g = gcd(a,m)`. A full period of `m/g` terms has remainders `b%g, b%g+g, ..., b%g+m-g` in some order. For a whole number of periods, subtract this remainder sum from the arithmetic sum of numerators and divide by `m`. Use the nearest period boundary and add or subtract the short tail. Subtracting an overshoot uses only the current formula.

Remove the linear and constant integer quotients of the tail. If the remaining slope exceeds half the denominator, reverse the index order and remove another integer slope. This leaves `0 <= a <= m/2` and `0 <= b < m`.

* **Strong** counts the levels crossed. Each positive level `j` contributes `n - ceil((j*m-b)/a)` terms if reached. Scan just these first crossing indices. A flat residual has no crossings.
* **Optimized** sums the same counts recursively with an iterative loop. Set `z,r = divmod(n*a+b,m)`. For levels `j = 1,...,z`, the contribution equals `((z-j)*m+r)//a`, including a possible final zero. Stop if `z == 0`. Otherwise the entire residual is `F(z,a,m,r)`. The new denominator is at most half the previous one and the new count is at most `ceil(n/2)`.

This is Euclidean floor summation. After period reduction, the loop takes logarithmically many steps with a constant number of integer variables. Integer widths still matter. All methods construct the ordered result and carry state between records within the call. There is no persistent index or cache.

## Costs and limits

The storage and camera jobs begin with an aligned recording schedule covering whole periods. The strong control can finish these records directly from the period formula. Other records use less regular sizes and spacings.

For seed 1 the clipped print job sends 71,230 terms to the direct scan, 3,767 after one crossing pass and 21 after repeated reduction. The last two methods also perform ten greatest common divisor calls each and 16 or 93 explicit `divmod` calls respectively. For short dimmer edits the corresponding scan counts are 2,378, 1,019 and 1,212. Extra dispatch and arithmetic can dominate small jobs.

These are selected work counts. They omit other integer arithmetic, branching and output construction. All three methods build a list of answers and return a tuple. The checker instruments separate imports, compares all answers against literal replay and restarts each job midway to check the carried state. An application that needs every individual rounded sample still has to produce those samples. The reduction relies on actual schedule parameters and cannot infer long runs from arbitrary raw observations for free.
