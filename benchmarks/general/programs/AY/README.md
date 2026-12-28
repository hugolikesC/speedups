# Share prefix work across readers

An immutable batch contains `(operation, sources, requests)`. Each request
`(i, n)` asks for the first n output values from source i, indexed from
zero. The answer is a tuple of complete tuples in request order, including
duplicates. Readers may keep all answers after the call.

| Operation | Source | One output value |
|---|---|---|
| `columns` | Printable ASCII bytes and tabs | Caret column after each character, starting at zero with tab stops every eight columns |
| `inventory` | Initial stock, capacity and a tuple of seven repeating daily changes | Stock after applying the day's change and clipping to zero and capacity |
| `line` | Integer endpoint heights and positive horizontal span w | Height at integer x on the fixed line from x = 0 to w, rounded to nearest with ties toward positive infinity |

Lengths are nonnegative and may reach the text length or w + 1 samples.
Inventory horizons can span multiple weeks. For example,

```python
from trial import optimized

job = ("columns", (b"a\tb",), ((0, 2), (0, 3), (0, 2), (0, 0)))
assert optimized(job) == ((1, 8), (1, 8, 9), (1, 8), ())
```

## Three strategies

All methods use the same application kernels. `direct` evaluates every
request. `strong` uses the request tuples directly as dictionary keys,
evaluates each distinct request once and gathers answers in original order.

`optimized` deduplicates the same way, then finds the greatest requested
length for each active source. It evaluates that length once and takes
one slice per distinct shorter answer. When every source has only one
requested length it uses the exact-request path after discovery. All
indexes and results are built inside the call. Only the answers escape.

For a given source the reply of length n must equal the first n values
of every longer reply. For example, a narrower viewport clips the same line.
Rescaling the endpoints to fit a new viewport would violate this rule.
The batch must be available together and source IDs must keep their
meaning throughout it. This method cannot anticipate future requests
in a changing stream.

## Costs and replay

For Q requests, U unique pairs and A active sources, the two indexed
methods require expected O(Q + U) dictionary work. The additional maximum
search uses O(U) work and O(A) entries. Kernel iterations total the sum of
requested lengths for direct, the sum over unique pairs for strong and
the sum of the A maximum lengths for optimized. Creating shorter tuples
still copies their references. Both indexed methods store O(Q) reply
references plus the sum of distinct pair lengths in tuple positions.
There is no cache between jobs.

The first three jobs mix preset and individual lengths. The fourth
uses short labels with exactly one length per label. It exposes the
extra search when exact memoization already captures all reuse. Very
cheap kernels and predominantly distinct sources also limit the benefit.

Run `python3 -B check.py` in this directory with Python 3.10 or later.
It checks both seeds, independent formulas, all three-request sequences
on two small sources per application, retained answers and edge cases.
