# Clip bulk edits to the positions that survive

A job supplies the complete script for one final export. An operation changes
a half-open interval of positions independently. It can use the old value at
the same position, or replace it using immutable input and constants. Only
the final tuple is observable. This excludes online intermediate replies,
neighbor dependencies, side effects and operations that can fail.

## Example

```python
from trial import direct, strong, optimized

job = ('format', ('a', 'b', 'c', 'd'), (
    (0, 4, True, '[', ']'),
    (1, 3, False, '<', '>'),
))
assert direct(job) == strong(job) == optimized(job) == ('[a]', '<b>', '<c>', '[d]')
```

The second instruction uses the original text. Wrapping the two middle lines
in brackets has no effect on the export. The first instruction can run over
`[0,1)` and `[3,4)` instead of all four positions.

## Contract and method

A payload is `(kind, initial_tuple, steps_tuple)`. Each instruction is
`(lo, hi, old, u, v)` with `0 <= lo <= hi <= len(initial_tuple)`.

* **paint** uses grayscale pixels. The shade at absolute position x is
  `(u + v*x) // 256`. Blend the old pixel and shade with integer weights
  `old` and `256-old`, add 128 and divide by 256 rounding down.
* **quotes** computes `(price*u + 500) // 1000 + v` in cents. A true
  `old` uses the current quote and false uses the initial nightly rate.
* **format** wraps a line in strings u and v. A true `old` wraps the
  current line and false uses the original.

All three implementations share the application loops. `direct` runs the
script in order. `strong` walks backwards with an integer bit per position.
A zero or false `old` makes every earlier write to its interval irrelevant.
The control drops fully hidden instructions and trims both ends of each
survivor to the smallest interval enclosing its live positions.

`optimized` also removes interior gaps. It extracts consecutive runs of live
bits from right to left, then reverses the plan to restore forward order.
With more than four runs it uses the enclosing interval to limit splitting.
Extra positions inside that interval are safe because each will be replaced
before export and cannot affect other positions. Gradient coordinates stay
absolute when a span is split.

## Costs and checks

For N positions and K steps, both planners use O(K ceil(N / word_bits))
mask work for nonempty arrays. The control emits at most K spans and the
splitter at most 4K. Both pay for planning, replay of every retained position
and materialization of the complete tuple. Temporary storage is O(N + K)
references plus masks and value storage. String work depends on characters
copied. The splitter needs sufficiently large hidden gaps to repay its extra
mask operations, allocations and loops. In the fourth job scattered rate
exceptions fragment most adjustments and trigger the fallback.

Run `python3 -B check.py` from this directory with Python 3.10 or later.
It compares both seeds and additional scripts against a per-position
interpreter, including all reset patterns on nine positions. Use
`trial.cases(seed)` to generate the four immutable jobs and `trial.label()`
for their descriptions.
