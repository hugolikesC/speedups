# Group a batch by first position

[The 64-line implementation](candidate.py) chooses between direct calls and grouping equal keys. It returns the answers in input order and the number of actual calls to the function.

```python
from candidate import run

rows = [["13:00", 1], ["08:30", 2], ["13:00", 3]] * 50

def minutes(row):
    h, m = map(int, row[0].split(":"))
    return 60 * h + m

values, calls = run(minutes, rows, key=lambda row: row[0])
assert values == [780, 510, 780] * 50
assert 2 <= calls <= len(rows)
```

Supply a finite list and a pure, deterministic function with safely shareable answers. The optional projection must be pure and defined for every item. Its result, or the item itself by default, must be a stable dictionary key. Equal keys must imply interchangeable answers.

## How it works

Lists shorter than 16 go straight through a comprehension. Otherwise the first answer and sometimes 12 more provide a timing estimate. Each probe evaluates an original position and counts toward the total. Cheap work can bypass hashing. If building the index takes too long, the direct path resumes after the completed prefix.

One dictionary operation per indexed position, `index.setdefault(k, i)`, returns the first position for that key. Dictionary insertion order gives the original representatives in order. A prefix of length `m` containing `d` different keys has already paid for the first `d` representatives. With `u` keys in the complete batch, grouping uses exactly `m + u - d` calls. A gather by integer position restores the answers without hashing the keys again.

For an unprojected list of plain bytes, strings or integers, the first 16 keys can suggest a short cycle. This shortcut requires a single built-in type throughout and an exact comparison of the entire list against the repeated prefix. A matching cycle contains every key. Any unfinished part of its first copy is evaluated in order.

These timing thresholds depend on the machine and can change the call count. Only equality permits reuse. Callback errors propagate, and a length check rejects premature termination of the key iterator. No results persist across batches. Storage grows linearly with batch size. Large keys, collisions, a misleading prefix or small batches of expensive repeats can favor another method. The timing guard cannot bound worst-case work.

## Reproduce

Use CPython 3.10+ and the standard library. Run in this directory with `PUBLIC` set to the checkout's `benchmarks/universal` directory.

```sh
python3 -B check.py
PYTHONHASHSEED=280173 python3.10 -B check.py --public "$PUBLIC" --bench
PYTHONHASHSEED=280173 python3 -B check.py --public "$PUBLIC" --bench
```

[The checks](check.py) force different decisions with a simulated clock and verify counts, identities, collisions, near-cycles, projected records and failures. The separate 247-batch public audit and local checks passed on 3.10.22, 3.14.8 and 3.15.3.

## Measurements

Each seed covers the same 27 public development cases. Two warmups precede seven timed rounds with fresh inputs and balanced order. Timing includes setup and result construction. Input generation, imports and validation stay outside the timer. The fixed methods are direct, grouped, cached and one-pass evaluation. Each score is the geometric mean of the fastest fixed median per case divided by the method's median. Higher is better. The last column compares direct evaluation with positions.

| CPython | Seed | E | F | Positions | Direct / positions |
|---|---:|---:|---:|---:|---:|
| 3.15.3 | 5284291 | 0.9979 | 0.9880 | 1.0096 | 1.7666 |
| 3.15.3 | 3917647 | 0.9934 | 0.9960 | 1.0092 | 1.7510 |
| 3.10.22 | 5284291 | 0.8786 | 0.8535 | 0.9349 | 1.6280 |
| 3.10.22 | 3917647 | 0.8883 | 0.8879 | 0.9364 | 1.6189 |

The 3.15 figures are medians of three complete runs on arm64. Positions edged out E and F on each seed each time. The margins are small and these cases informed development. On 3.10 a single run favored the fixed methods chosen with hindsight. The worst individual positions score was 0.8836 on 3.15 and 0.7435 on 3.10.

Two separate checks hash 160 fresh 8 KiB buffers with SHA-256. On 3.15 a four-buffer cycle took 92.8 µs with positions, 98.0 µs with F and 550.4 µs directly. With 160 distinct buffers positions took 588.5 µs against 550.2 µs directly, about 7% slower. Both checks are outside the 27-case score.
