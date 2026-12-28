# Reuse a calculation over a fixed set of keys

A device uploads readings as bytes. Zero marks a missing sample. Every other code uses one of two adjustments. The calculation depends on the code and the current settings, so the same table can translate a million readings.

~~~python
from speedups.accelerator import Accelerator

def calibrate(code, read):
    if not code:
        return None
    return min(255, code + read("low" if code < 128 else "high"))

engine = Accelerator(verify=True)
convert = engine.watch(calibrate, {"low": 2, "high": 4}).bytes()
assert convert(b"\0\x03\x80\xff") == b"\x05\x84\xff"
assert convert(b"\x03\x80", {"high": 8}) == b"\x05\x88"
assert convert(b"\x06\0") == b"\x08"
assert convert.stats.inputs == 2 and convert.stats.evaluations == 0
~~~

The terminal `bytes()` accepts only plain `bytes`. For each input byte its final pipeline value must be a plain integer from 0 to 255, or `None` to omit the byte. An intermediate `None` still passes to the next transformation. The implementation calculates all 256 final values, builds a translation table and a deletion set, then uses `bytes.translate`. A later request can reuse the table even when every position changes.

## Gather or rank a tuple

For a known positive integer size, `table(size)` evaluates the same [map or watch pipeline](accelerator.md) on `range(size)`. Call the resulting stream with a plain tuple of plain integers within that range. The answer is a tuple in request order. Repeated keys appear as many times as requested. A final `None` stays in the answer.

~~~python
from speedups.accelerator import Accelerator

lengths = (12, 25, 8, 21)
plan = Accelerator().map(lengths.__getitem__).then(lambda n: (n + 4) // 5)
counts = plan.table(len(lengths))
leaders = plan.top(2).table(len(lengths))
assert counts((3, 0, 1, 3)) == (5, 3, 5, 5)
assert leaders((3, 0, 1, 3)) == (0, 2)
~~~

With `top(k)`, every key in the domain must have a plain integer score and each request must supply at least k positions. Equal scores favor earlier positions. Both terminals finish a calculation. You can put `then` before either one, and `top` before `table`. Use `emit` separately for complete JSON output.

## Costs and guarantees

* Every key must be valid, even on an empty request or after a field update. A missing key that would raise an exception makes the domain unsuitable. The first request may evaluate every key. A change can trigger work on keys that are absent from the request.
* Table setup takes space proportional to the declared size. Choose the size from a trusted application bound. Capacity limits retained work, including the cached domain results. The declared key tuple, a temporary table and each requested output still need their own storage. To keep a whole table for reuse, set capacity at least as large as the domain. Direct mode and zero capacity rebuild it each time.
* `stats.inputs` counts requested positions. Other counters describe the calculation over the domain. Verification recomputes the domain independently and also checks the gather, translation or ranking. A failure leaves the fields and previous successful counters unchanged. The next call may rebuild saved work. `clear()` preserves committed fields. `reset()` restores the copy made when deriving the terminal.
* Compare a direct calculation, a dictionary caching only requested keys and a tailored table if you already have one. A large sparse domain, a short stream or frequent changes can make a full table expensive. If the task is already a fixed byte translation, using `bytes.translate` directly avoids most of this setup.
