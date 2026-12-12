# File sync and document processing

Four generated workloads exercise ordered evaluation on fresh bytes. Each batch
models work already in memory. No files, network requests or packages are needed
beyond these scripts and CPython 3.10 or later.

## Running the checks

```sh
python3 -B check.py
python3 -B check.py --timings --seed 41
```

The first command compares both a direct loop and simple dictionary reuse
against independent reference functions. It checks output values, types, order,
input stability, key counts and the fresh identities of all containers, strings
and byte payloads within and between two live batches. Extra examples cover
empty input, mixed line endings, changed paths, Unicode whitespace, HTML
escaping, changes of preview length and bytes outside a valid read.

The second command adds timing controls. The [measurement notes](SUMMARY.md)
give one local run and the interpretation of its costs.

## Calling the generator

```python
from cases import cases

for name, fn, make_items, key in cases(41):
    items = make_items()
    answers = [fn(item) for item in items]
    print(name, len(answers))
```

Use an integer seed. Each call to a factory recreates equal input values in
the same order with its own random generator. Create a new batch before each
timed run. Leave its values untouched until the timer starts so the first
hash of each new byte string counts. Build any reference answers on a separate
batch.

Each operation is pure and returns immutable values. If a projection is
present, equal projected keys imply equal answers within that case. Otherwise
the entire item serves as its key. A cache can use ordinary dictionary equality
and must preserve the order and multiplicity of the output. Results may include
`None`. The cases share no cache.

| Case | Positions | Input | Equality key | Result |
| --- | ---: | --- | --- | --- |
| `o-profiles` | 576 | Path and INI bytes | Original bytes | Normalized byte length, line count and SHA-256 digest |
| `o-endings` | 2,048 | Markdown bytes | Whole item | First LF or CRLF width and final LF flag |
| `o-previews` | 768 | List of destination, UTF-8 bytes and limit | Bytes and limit | Escaped preview text |
| `o-tails` | 768 | Slot, buffer and valid count | Valid prefix bytes | Half-open nonzero extent or `None` |

Keep the profiles in order to preserve the three phases. All Markdown reports
are distinct. Preview rows are unhashable lists. Short reads leave unrelated
bytes in the suffix, so key construction for that case copies a slice.
