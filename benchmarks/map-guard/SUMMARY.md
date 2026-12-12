# A guarded alternative to fixed sampling

For 64 distinct 262,144-bit integers, calling `int.bit_length` took 2.011 ms
through v0.7 AdaptiveMap and 3.38 µs through the guarded policy. That 596×
recovery measures an unusually costly hashing regression in v0.7. **Direct
map still won at 1.33 µs**, about 2.53× faster than the guarded policy.

Keep the policy experimental. Randomly shifted probes,
a more complete check near the sampling boundary and a route that avoids
hashing giant keys repaired the four targeted losses. The checked Python
version spends too much time validating small text keys for a general default.
An optional CPython helper or an explicit guarantee about key shape reduced
that overhead. Nothing here guarantees faster execution on unseen inputs.

## Before and after

These are median milliseconds over nine shuffled trials on CPython 3.13.18
and macOS arm64. “Public” is v0.7 AdaptiveMap. “Guard” is the strict
policy with the optional compiled validator. Every output was compared to
a direct comprehension. All times include creation of a new batch operation.
Input construction, answer checks and native compilation are separate.

| Workload | Direct | Grouped | Full cache | Public | Guard |
| --- | ---: | ---: | ---: | ---: | ---: |
| Hidden repeats | 5.438 | 1.539 | 1.214 | 5.561 | 1.429 |
| Same tail shuffled | 5.427 | 1.633 | 1.248 | 1.342 | 1.466 |
| Reverse skew | 0.921 | 21.443 | 7.418 | 14.627 | 0.962 |
| Very wide integers | 0.0013 | 3.004 | 1.012 | 2.011 | 0.0034 |
| One missed duplicate | 19.179 | 15.263 | 15.381 | 19.165 | 15.364 |
| Same tail with two items swapped | 19.696 | 15.613 | 15.674 | 16.025 | 15.903 |

Hidden repeats fell from 4,160 to 576 evaluations. The reverse case became
faster **despite rising from 3,648 to 4,160 evaluations** by avoiding costly
integer hashes. Both wide-key policies still lost to direct map. The one-gap
case saved a large square root. The shuffled control regressed 9.2%.

For the 11 ordinary public workloads, the geometric mean of public time
divided by guard time was 1.037× on Python 3.13 and 1.073× on Python 3.15.
Ratios of summed medians were 1.084× and 1.145×. Worst individual slowdowns
were 3.7% and 2.2%. Compile and load took 182 and 190 ms respectively.
The strict pure-Python version had geometric factors 0.878× and 0.896×.
Allowing trusted homogeneous text, byte or flat tuple batches produced
1.041× and 1.065× without a compiler. Small changes can reflect timing noise.

## Remaining limits

Strict mode verifies exact built-in types and sizes before hashing candidate
keys. Each ordinary cache wave contains at most 2,048 positions. The
4,096-key cutoff applies **after** a wave, allowing up to 6,143 entries.
A slow wave or failed preflight sends remaining positions to direct map.
This bounds table growth and the shape of each hashed value. It cannot bound
total runtime, user key extraction, equality cost or the size of results.

An earlier identity-only treatment of giant integers made 128 separate
calls on 128 fresh but equal objects. The final route measures the first
call, then either goes direct or compares short signatures followed by exact
equality. In five trials on the same 32,768-bit copies it made one call,
taking 0.593 ms against 1.156 ms public. A false signature match ends reuse.
A later change in input type or cost can still hide repeated work. Arbitrary
object keys use identity, so separate equal objects may lose reuse.

These examples guided development. Treat them as regression cases. Prefer
direct execution for cheap work, explicit grouping for predictable repeats
and a checked policy for mixed inputs when its setup cost can be amortized.

## Reproduce

From `benchmarks/map-guard`, run `python3 -B check.py` and `python3 -B bench.py`.
Add `--native` to each command to compile the optional helper. For the separate
oversized-input check run `python3 -B tradeoff.py`. See `README.md` for setup,
input requirements and the precise measurement settings.