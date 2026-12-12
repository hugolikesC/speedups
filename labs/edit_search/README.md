# Exact edit search with a lossless segment index

Find every catalog entry within a Levenshtein distance or return all
nearest ties. Each insertion, deletion or substitution of one Unicode code
point costs one. A transposition costs two edits in the ordinary case.
Matching is case-sensitive. Combining marks and composed characters can
differ. No text normalization, tokenization or grapheme segmentation occurs.

## Example

Use 64-bit Python 3.9+ on a POSIX system with a C++17 compiler. The first
catalog in a process builds and loads the library in a temporary directory
unless you supply an engine. There are no Python package dependencies.

```python
from edit_search import Catalog

labels = ["Mira bag 12", "Mira bag 12", "Mira bag 13", "Míra bag 12", "東京 12"]
with Catalog(labels, indexed_radius=2) as catalog:
    best = catalog.nearest("Mira bg 12")
    assert [h.index for h in best.matches] == [0, 1]
    assert best.matches[0].distance == 1

    found = catalog.within("Mira bg 12", 2)
    assert [h.distance for h in found.matches] == [1, 1, 2, 2]
    print(found.stats.candidates, found.stats.scored)
    assert not catalog.nearest("東京 11", max_distance=0).matches
```

Results are ordered by distance and then original input position.
Duplicate strings retain their separate indices. An empty catalog or
an unsuccessful bounded search returns an empty tuple of matches.
Unbounded `nearest` checks the full length-grouped catalog when the
index finds no neighbor inside its guaranteed radius.

Use a catalog for many queries, close it afterwards, and create a new
one if the input changes. Calls on the same catalog are serialized.
The input is a collection of Python strings and may include empty strings,
embedded NULs, supplementary characters and lone surrogates. UTF-32 is
used internally to preserve code points. The library supports string
lengths and requested distances up to \(2^{29}-1\). Entry and posting
counts must each be below \(2^{32}-1\). Available memory is a practical
constraint long before these limits on many machines.

| Setting | Behavior |
| --- | --- |
| `indexed_radius=2` | Build three segments per sufficiently long entry. The supported index radius range is 0 through 8. |
| `indexed_radius=None` | Store lengths and symbol masks, skipping the segment tables. |
| `method="auto"` | Default. Use the index when it covers the request. For wider radius queries, use the exact scan. |
| `method="scan"` | Length-grouped scan with the symbol-mask filter. |
| `method="plain"` | Length-grouped scan with the same optimized scorer and no symbol filter. |

For a library shared across Python processes, build a file once in a
chosen directory and load that trusted file with `Engine(path)`. Pass
`engine=engine` to `Catalog`. The build respects `CXX`, `CPPFLAGS`,
`CXXFLAGS` and `LDFLAGS`.

```sh
python3 -c 'from edit_search import build; print(build("."))'
python3 edit_search.py
python3 check.py
python3 bench.py --quick
python3 bench.py --json > local-results.json
python3 bench.py --report local-results.json
```

## Why the filtering is lossless

Let the index radius be \(R\) and the current cutoff be \(k\le R\).
Split a catalog entry of length \(n\ge R+1\) at
\(\lfloor ni/(R+1)\rfloor\), for \(0\le i\le R+1\). There are
\(R+1\) disjoint, nonempty segments. Entries too short for this scheme
go directly to the length and symbol checks.

Suppose some alignment to the query costs at most \(k\). Divide that
alignment along the segment boundaries, assigning each insertion at a
boundary to one of its neighboring segments. Let \(C_i\) be the cost of
the first \(i\) segments. The integer sequence \(C_i-i\) starts at
zero, ends below zero, and decreases by at most one at each step.
At its first fall below zero we must have \(C_i=i\) and
\(C_{i+1}=i\). So segment \(i\) is unchanged, and \(i\le k\).
Exactly \(i\) edits precede it and at most \(k-i\) follow.

Write the segment as \([a,b)\), the query length as \(m\) and its
position shift as \(d\). The length changes on either side imply

\[
 |d|\le i,\qquad |m-n-d|\le k-i,\qquad
 0\le a+d,\quad b+d\le m.
\]

The index checks precisely those shifts for every eligible length and
segment. A hash of the segment, length and segment number retrieves
possible rows. Collisions can add work. The final distance check removes
spurious candidates. Repeated postings are deduplicated by row, preserving
duplicate labels. Shrinking a nearest-search cutoff after finding a hit
still retains all ties.

A second filter stores the set of code points modulo 64 as one 64-bit
mask. Every bucket present only in the catalog word requires a deletion
or substitution. If the query is longer it also needs at least \(m-n\)
insertions. Add these two lower bounds and repeat in the opposite
direction. Colliding symbols can weaken the bound. Every rejected row
already exceeds the cutoff.

### Exact scoring

For queries of one through 64 code points, Myers' bit-vector recurrence
updates a full dynamic-programming column in machine words. The final
distance can fall by at most the number of unconsumed catalog characters,
so an early cutoff is safe. Empty strings and zero cutoffs have direct
checks. Longer queries use two DP rows after trimming shared ends.
Any path costing at most \(k\) stays within \(k\) columns of the main
diagonal. An entire row above the cutoff rules out every such path.
A score above the cutoff is only used to reject a row.

`check.py` compares every method against an independent Python DP oracle.
The full suite includes 17,161 pairs over a binary alphabet across seven
index settings, edits exactly on segment joins through radius eight,
duplicates, mixed scripts, NUL, composed and decomposed accents,
supplementary characters and the 63/64/65 code-point transition.

### Counters and memory

- `length_eligible` is the initial number of entries allowed by the
  length bound. For unrestricted nearest queries this is the whole catalog.
- `probes` counts segment lookups and `postings` counts matching hash
  entries before deduplication. `candidates` counts rows considered after
  deduplication or visited directly in a scan.
- `rejected` counts candidates removed by cheap bounds and `scored`
  counts distance calls. The latter includes direct empty-string and
  equality checks. `bit_parallel` and `banded` count the two main kernels.
- `used_index` and `fallback` flag each search phase. When a nearest
  search falls back, a row may be visited in both phases. Total counters
  include both. `index_candidates` and `index_scored` isolate the first.
- `catalog.index_bytes` measures reserved native storage for bucket heads,
  posting lists and per-row visit markers. It excludes shared catalog
  storage such as UTF-32 text, original labels and lengths, temporary
  build buffers, result storage and the Python runtime.

## Matched measurements

[benchmark.json](benchmark.json) stores the raw timings, candidate counts
and input and result digests. The included run used an arm64 Mac, six
trials per case and all six orders of the three methods. Each trial builds
a fresh catalog and times continuously through its first query and first
complete batch. It then repeats the full batch for the warm measurement.
Medians are taken separately. Python result construction is included.
Input generation, result verification, library setup and teardown are
outside the timings. Compilation took 1.111 s and loading took 0.269 s
on this host. A one-off invocation that compiles on demand pays both.

All inputs are generated locally. About one in 31 entries deliberately
duplicates the preceding label. The spelling fixture uses pronounceable
synthetic syllables. Product names combine a brand, object, color and
numeric code. Queries include exact words and random edits. The nearest
mix substitutes unrelated queries for one in eight requests. The misses
case uses only unrelated queries. The shared case leaves the same leading
text on every label and edits only the suffix.

| Case | Entries | Requests | Operation |
| --- | ---: | ---: | --- |
| tiny | 64 | 32 | Radius 2 |
| spellings | 32,768 | 128 | Radius 1 |
| products | 40,960 | 128 | Radius 2 |
| nearest | 40,960 | 96 | Global nearest, initial radius 2 |
| misses | 8,192 | 32 | Global nearest, initial radius 2 |
| shared | 8,192 | 64 | Radius 2 |

The candidate, scoring and fallback totals are for one batch.
Every method returned the same ordered hits for each query.

Case | Method | Build ms | Build + one ms | Warm batch ms | Build + batch ms | Candidates | Scored | Fallbacks
---|---|---:|---:|---:|---:|---:|---:|---:
tiny | plain | 0.015 | 0.022 | 0.181 | 0.203 | 1,157 | 1,157 | 0
tiny | scan | 0.012 | 0.018 | 0.156 | 0.171 | 1,157 | 37 | 0
tiny | auto | 0.016 | 0.022 | 0.160 | 0.176 | 67 | 36 | 0
spellings | plain | 3.563 | 3.679 | 17.029 | 20.698 | 932,717 | 932,717 | 0
spellings | scan | 3.579 | 3.612 | 3.232 | 7.018 | 932,717 | 1,366 | 0
spellings | auto | 4.691 | 4.702 | 0.611 | 5.382 | 1,030 | 188 | 0
products | plain | 5.151 | 5.383 | 85.392 | 92.452 | 2,683,052 | 2,683,052 | 0
products | scan | 5.186 | 5.235 | 10.065 | 15.475 | 2,683,052 | 10,641 | 0
products | auto | 7.212 | 7.261 | 2.315 | 10.391 | 79,194 | 6,161 | 0
nearest | plain | 4.880 | 8.743 | 114.878 | 114.112 | 2,059,207 | 2,059,207 | 0
nearest | scan | 4.898 | 8.870 | 72.490 | 78.141 | 2,059,207 | 809,592 | 0
nearest | auto | 7.164 | 10.877 | 45.537 | 52.899 | 534,693 | 480,337 | 12
misses | plain | 1.050 | 1.781 | 23.542 | 24.740 | 262,144 | 262,144 | 0
misses | scan | 1.109 | 1.882 | 24.703 | 25.050 | 262,144 | 258,725 | 0
misses | auto | 1.485 | 2.247 | 24.543 | 26.030 | 262,144 | 258,725 | 32
shared | plain | 0.742 | 1.199 | 28.991 | 30.089 | 524,288 | 524,288 | 0
shared | scan | 0.723 | 0.835 | 5.239 | 5.906 | 524,288 | 29,431 | 0
shared | auto | 1.031 | 1.166 | 6.791 | 7.551 | 524,288 | 29,431 | 0

In the product case the index took 2,654,208 extra bytes. It reduced
2,683,052 length-eligible visits to 79,194 candidates and 6,161 distance
calls. The warm batch ran 4.35 times as fast as the stronger scan and
the first batch including construction ran 1.49 times as fast. For a
single product query the scan won. The index also lost at 64 entries,
on the common-prefix workload and when every nearest request fell back.
Long strings are covered by correctness tests. The timing fixtures use
short strings, so these timings do not characterize long-text workloads.
Measure the expected distribution of lengths, edits, shared fragments
and repeated use before choosing an index radius.
