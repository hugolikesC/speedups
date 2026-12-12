# Independent audit of incremental timing records

`audit.py` checks decoded JSON and recomputes scores from individual timed rounds. It uses the Python 3.10+ standard library and reads no files. Run the self-test in this directory with `python3 -B check.py`. Every fixture is synthetic.

## API

- `verify(record)` checks a single record and returns a dictionary keyed by method, including `direct`.
- `pooled(records)` takes the two seeds of one stage in either order and returns the same score format.
- `by_stage(records)` checks all four records together, including the common method list and environment. It returns separate `streams` and `source` scores.

Pass ordinary Python objects from `json.loads`. Invalid records raise `ValueError`. These functions leave inputs unchanged. To try the API with the included examples, run this in the same directory.

```python
from audit import verify, pooled, by_stage
from check import _example

a = _example("source", 399989)
b = _example("source", 771217)
print(verify(a)["direct"])
print(pooled([a, b])["indexed"])
both = by_stage([a, b, _example("streams", 399989), _example("streams", 771217)])
print(both["streams"]["trie"])
```

## How to read the scores

One observation is one case at one seed. For each method, sort its times for that observation and take the arithmetic mean of the two middle values. Divide the direct median by the method median. A ratio above one favors the method. Each observation has equal weight, so a two-seed pool contains 24 observations for streams or four for source.

| Field | Meaning |
| --- | --- |
| `geomean` | Geometric mean of the observation ratios |
| `wins` | Count of ratios strictly above 1 |
| `wins_gt10` | Count strictly above 1.10, meaning over 10% higher speed |
| `wins_gt10x` | Count strictly above 10, meaning over tenfold speed |
| `worst` | Smallest direct-to-method ratio |
| `total_ns` | Sum of that method's case medians in nanoseconds |
| `total_ns_x2` | Twice the same total as an exact integer |
| `observations` | Number of case and seed combinations |

Time totals answer a different question from typical relative speed. A test has ratios 2, 1, 1/32 and 1. Their geometric mean is 0.5, yet the method takes only 175 ns in total against 244.5 ns for direct. Its one win comes on the most expensive case.

The audit stores doubled medians as integers. It tests the 10% threshold with `10 * direct > 11 * method`, which distinguishes ties even when two ratios round to the same float. It multiplies integer numerators and denominators separately. To round the geometric mean, it finds the two adjacent binary floats around the positive root and compares the exact product with their midpoint raised to the observation count. Midpoint ties round to even. Ratios must round to positive finite floats. Half-nanosecond totals use a float for `total_ns`, so use `total_ns_x2` for exact arithmetic on large totals.

## Integrity checks

Each record declares a Python version, machine, OS, seed 399989 or 771217, and hash seed `"280173"`. Machine and OS are nonempty labels. Pooled records must agree on the environment and method order. Each stage has the same ordered, unique case names across its seeds. Streams has two cases each for `f-`, `g-`, `h-`, `j-`, `o-` and `p-`, in that order. Source has two `n-` cases.

The ordered method list starts with `direct`, `flush`, `validate`, `indexed` and continues with a nonempty subsequence of `A`, `B`, `E`, `trie`. For **m** methods, each case supplies exactly **2m** timed permutations after warmups have been discarded. Every method occupies every position twice. Each directed pair of distinct methods occurs twice at neighboring positions within a row. Whole orders may repeat. The self-test covers all 15 eligible lists and independently breaks each of the three schedule rules while preserving the other two.

Frame counts and times are positive integers. Output, call and read counts are nonnegative integers. Booleans fail these checks. Direct makes one call per output. The other fixed controls make at most that many calls. If present, `trie` makes no more calls than any method. A call can make zero reads.

The work check also uses a necessary consequence of the opaque evaluator contract. Every distinct request and sequence of read answers must have been evaluated at least once. Otherwise an evaluator could return a different answer only on that unseen sequence. Thus an empty request stream permits no calls, a nonempty one needs a first call, and the maximum reads in a single invocation cannot exceed any method's total reads. If one method needs only one invocation, every invocation must follow the same trace and have the same read count.

These checks cannot establish output correctness from aggregate counters or detect duplicate JSON keys already discarded by a decoder. The `sources` object is opaque. Source digests, the precise randomization procedure and the execution of discarded warmups require separate evidence.
