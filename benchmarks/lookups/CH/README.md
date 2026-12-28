# First-minimum reference and workload validator

`reference(spec, requests)` accepts valid inputs of any supported size. The spec is a tuple of 1 to 2³¹ integers in [−10⁹, 10⁹]. Each request is a tuple of `(left, right)` pairs with `0 <= left <= right <= len(spec)`.

The result is a list with one tuple per request, preserving order and duplicates. Each nonempty half-open interval gives its minimum and the first absolute index attaining it. An empty interval gives `(None, None)`. An empty request gives `()`.

```python
from validate import reference

assert reference((9, 2, 2), [((1, 3), (3, 3)), ()]) == [
    ((2, 1), (None, None)), ()
]
```

`validate((spec, requests))` returns the same replies or raises `ValueError`. It requires exact built-in types throughout, including a tuple sample, a list of requests and integer values and endpoints. It rejects booleans and subclasses. A workload must have 1,024 to 16,384 values, 64 to 100 requests, at most 80 intervals per request and a summed interval length of 100,000 to 5,000,000 inclusive. Each occurrence counts. At least one interval must be empty and at least one must have its minimum at two distinct indices. One sample cannot establish case naming, determinism or variation across seeds.

Each interval is scanned independently from left to right. A strict decrease replaces the first index and clears the tie flag. Equality sets the flag without moving the index. Only the final flag counts. For N values, R requests, Q intervals and summed length L, reference time is O(R + Q + L) and validation time is O(N + R + Q + L). Both use constant auxiliary space beyond the input and O(R + Q) output storage. Repeated large ranges incur repeated work.

Run `python3 -B check.py` from this directory with CPython 3.10 or later. The checks compare against slice minima and exercise boundaries, invalid samples and saved replies.
