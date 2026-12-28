# Search complete documents

Use one search object for a stream of documents that share a trusted Python regular expression. The engine can skip work in two places. It can make a mandatory literal easier for the regex engine to find, and it can reuse a previous answer when a complete document repeats.

```python
from speedups.accelerator import Accelerator

pattern = r"\bID-(?P<number>\d+)"
flags = 0
search = Accelerator().search(pattern, flags)
documents = ("ID-7 and ID-21", "none", "ID-7 and ID-21")
rows = search.apply(documents)

assert rows[0][0].values == ("ID-7", "7")
assert rows[0][0].spans == ((0, 4), (3, 4))
assert rows[0][0].names == (("number", 1),)
assert rows[1] == ()
assert rows[2] == rows[0]
search.clear()
```

Pass a plain `str`, plain `bytes` or compiled pattern over one of those types. Flags follow `re.compile`. Supply a plain tuple of documents of the matching plain type. An empty tuple, an empty document and a repeated document are all valid. Use one caller at a time.

## Results

Each reply is a tuple with one tuple per document. Each inner tuple follows `finditer` order, including any empty matches. A `Hit` is an immutable named tuple.

| Field | Meaning |
| --- | --- |
| `spans` | Half-open start and end pairs for the entire match at index zero, then every numbered group. An absent group has span `(-1, -1)`. |
| `values` | The corresponding matched text or bytes. An absent group has value `None`. A participating empty group has an empty value. |
| `names` | Pairs of group name and number in declaration order. Use `hit.values[dict(hit.names)["number"]]` to read a named capture. |
| `lastindex`, `lastgroup` | The same values as on the original Python match. |

Spans use character indices for text and byte indices for bytes. A capture inside a lookaround can extend beyond the full match. Callers may retain earlier replies across later calls and resets.

## Strategy, limits and checks

- `auto` and its alias `reuse` try literal promotion once and store exact answers by document value. The least recently used document is evicted first. The search engine defaults to 128 entries. A capacity of zero disables storage while preserving compilation choices.
- `direct` uses the original expression and scans every document. A possible locale-dependent bytes expression also bypasses storage because changing the active locale can affect a later match.
- `verify=True` independently scans every requested document with the original pattern, even on a cache hit. A disagreement raises `AssertionError`. This additional work can outweigh any savings.

`search.stats` is an immutable snapshot. `requests` counts documents from successful calls, including repetitions within a batch. `hits` counts reused rows, including rows with no matches. `misses` counts the remaining requests. `size` counts retained documents and `capacity` is the configured entry limit. Invalid inputs leave state unchanged. A scan or verification failure discards cached entries and preserves the earlier successful counters. `clear()` resets the counters and cache and keeps the expression.

Capacity bounds the number of entries. A large document or a pattern that produces many captures can still take considerable memory. Verification, cold compilation, document hashing and materializing all matches can outweigh reuse. Use ordinary streaming `finditer` when you need only a few results from a very large input.

## Why a prefix can move

`compile_auto(source, flags=0)` returns a native `re.Pattern`. It validates the original first. For a recognized sequence of zero-width tests A followed by a mandatory case-sensitive literal M and the rest S, the replacement is `M(?<=AM)S`. At the end of M the fixed-width lookbehind places A exactly at the original start and checks the same literal. The inserted pieces add no captures. A failed test leaves the engine free to consider overlapping later starts.

The compiler limits the copied prefix, avoids quantified atoms and declines uncertain syntax, unsupported flag combinations and directly anchored starts. If the rewrite cannot compile with the original capture layout, it keeps the original. A successful rewrite changes the visible `.pattern` spelling. This technique uses the standard regex engine and inherits its backtracking costs. Use trusted patterns.
