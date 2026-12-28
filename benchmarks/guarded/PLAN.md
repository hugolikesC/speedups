# Searching for a literal after a fixed exclusion

## Question and scope

Does placing an exact nonempty literal before the lookbehind improve
elapsed search time over both the direct regular expression and strong
manual controls? Measure a fresh expression and a prepared scanner
separately. The primary transfer comparison is ordinary traffic with a
prepared scanner against the lowest control median per job. Give full
results for compilation included, adverse traffic, each individual
control and the known project example. Keep all four methods fixed.
There is no training, winner selection or change after enrollment.

For a marker M, forbidden immediate prefix U and trusted suffix S, the
reference concatenates `(?<!`, escaped U, `)`, escaped M and S. Use
the corresponding bytes syntax for bytes. No external flags. Require
S to be a standalone sequence, so wrapping it in a noncapturing group
has exactly the same meaning. At each accepted start consume a full
match and continue from its end. Each document starts a fresh search.

## Four methods

- **Direct** compiles the reference once per pass and uses its
  `finditer` on each document.
- **Find** compiles escaped M followed by S. Use `str.find` or
  `bytes.find` to locate M. At start i reject `doc.endswith(U, 0, i)`.
  Otherwise try the compiled `match(doc, i)`. On either failure
  continue at i+1 to keep overlapping candidates.
- **Screen** compiles the same unguarded expression and prepares U+M.
  If U+M is absent from a document, unguarded `finditer` is exact.
  Otherwise use repeated unguarded `search` and test the preceding
  literal. After a rejection resume one position past the rejected
  start, even if another valid marker falls inside that rejected match.
- **Guarded** calls the unmodified `speedups.guarded.compile_guarded`
  and uses its `finditer`. It matches escaped M first, then checks a
  negative lookbehind for U+M. At that point M has just matched, so
  the combined literal is present exactly when U immediately preceded
  the start. The suffix can still see the entire original document.

## Known project example

Use the early, middle and late public commits and complete ordered
Markdown page inventories in [the path experiment](../paths/PLAN.md).
Use the original loader to check regular-file inventories, blob identities,
local-link answers and metadata digests. Read the same UTF-8 pages in
the same order. Exclude Git access, tree construction, I/O, resolution,
decoding and all other input preparation from measured search. The
fixed expression below is the trusted original on those fixed pages.

~~~text
(?<!!)\]\(([^#()\s]*)(?:#[^)]*)?\)
~~~

Include all raw regex matches before label or URL filtering. This
counts a narrow textual convention, including occurrences in code
examples. These three revisions share a project and motivated the
experiment. They have no weight in transfer summaries.

## Independent applications

Freeze the driver, methods, tests, reporter, plan, original fixture
code, package method and 99 source pins A through CU before importing
any application. Enrollment reads only bytes for hashing. Missing
slots get null pins. Use a separate held directory during enrollment
if needed. Never substitute a different source for a missing or
rejected slot.

Let L be the unsigned manifest body with sorted keys and compact ASCII
JSON. For decimal integers i starting at zero, append L to the ASCII
prefix `guarded/streams/i/`, replacing i with its decimal spelling.
Interpret the SHA-256 digest as an unsigned big-endian integer. Take
its remainder modulo 2³¹−1 and add one. Keep the first two distinct
values other than the development seeds 1 and 2. No reseeding.

Each `applications/CODE/workload.py` exports a stable `label()` in
lowercase ASCII kebab case up to 80 characters and a deterministic
`cases(seed)`. The latter returns a plain dictionary keyed by
`ordinary` then `adverse`. Each value is a plain tuple
`(marker, unless, suffix, documents)`. Documents form a plain tuple.
All strings share one exact built-in type, str or bytes. The same
pattern applies to all four cases of the application. Both streams'
inputs must vary with seed. Generate twice to check determinism.

- Each literal has 1–32 characters or bytes. Suffix length is 0–256.
- Use 1–128 independent documents totaling 16,384–98,304 units per
  stream. Allow up to 16,384 literal marker starts including blocked
  positions and overlaps. Require 1–2,048 accepted matches.
- Use at most six capturing groups. The finite subset admits literals,
  ordinary escapes, anchors, classes, numbered and named captures,
  noncapturing groups, grouped alternatives, optional atoms or groups
  and bounded single-character repetition up to 128. No ungrouped
  alternation, flags, lookarounds, backreferences, conditionals,
  unbounded or open repeats, lazy or possessive qualifiers or
  repeated groups beyond an optional group. Patterns must be simple
  and unambiguous in practical use.

The transfer preflight parses the supported subset before any complete
search. Count possible paths as a product along a sequence and a sum
over alternatives, allowing one path for each bounded repeat length.
When the path count times (suffix length + 1) times the marker count
exceeds two million, walk the greedy finite choices on the actual
documents from every candidate suffix start, including blocked and
overlapping ones. Stop each walk on success and reject the stream if
their combined traversal exceeds two million node visits. The walk
needs only a document position and the remaining sequence because
there are no references to captured text. This admission rule counts
visits in the finite walker. Regex engine work can differ. Use
only trusted sources. Keep the original fixed historical regex and
pages separate from this admission rule.

A preflight rejection excludes that application uniformly before
timing its four jobs. Record the stage and reason. An unexpected
method error or answer discrepancy aborts measurement. Keep all
matched application slots in the paired summaries and list all
unavailable or inconsistent slots.

## Clocks and answers

Use ordinary GIL CPython 3.13 and 3.15 with garbage collection enabled,
no site initialization, no bytecode writes and PYTHONHASHSEED=280173.
Run one interpreter at a time on the same host. Loading, imports,
application construction, validation and reporting stay outside the
clocks. Use the same immutable documents and pattern literals for
each method. Search all documents in order and hold the complete
tuple of tuples of match objects through the stop.

1. **Cold** clears the regular expression cache outside the clock.
   Start `perf_counter_ns` before method-specific setup and compilation.
   Include collecting all matches and dropping the local scanner.
   The regex cache and retained matches can still hold the pattern.
   This measures a compilation cache miss in a warm process.
2. **Compiled** clears the cache and builds the scanner outside the
   clock. Measure collecting the same matches with the ready scanner.

Verify after each pass against the full ordered Direct result. Include
whole-match text and spans, each capture's text and span, absent and
empty captures, named values and group numbers, lastindex and lastgroup.
Require the original document object. Search-control details such as
`.pos`, `.re.pattern` and scanner identity are outside the output contract.
Signature construction and dropping the answers are excluded. Store
unambiguous, type-framed SHA-256 identities of inputs and answers.

Run cold then compiled for each job. Take one full collection before
each stage and a young-generation collection before starting each clock.
One unscored warmup precedes two balanced four-round blocks. Sort the
method names by the digest of the compact JSON array of job name,
stage, block number and method name. For each block, take the four
cyclic relabelings of positions 0, 1, 3, 2 in this order. Each method
occupies each position twice across the scored rounds, with every
directed adjacency occurring twice. Keep the warmup, order and all
nanoseconds. Jobs run in history order, then slot order, seed order
and traffic order. Optional separate batches partition that order
into history and three consecutive groups of 33 slots. Combine only
four distinct complete batches with the same manifest and runtime.

## Reporting

Compare the sums of the fourth and fifth sorted scored nanoseconds,
twice each median. For each control and the best individual control
chosen in hindsight per job, divide control median by Guarded median.
Above one favors Guarded. Give exact strict wins, ties and losses,
geometric mean ratios, extremes and the ratio of summed medians.
Provide individual results including every faster control. Separate
traffic type, build and clock boundary. An application earns four wins
only by winning on both seeds on both releases. Count these for each
control, including the hindsight best. Exclude unpaired slots from
both sides of paired totals. These jobs share code and seeds. They do
not establish a guarantee for arbitrary regular expressions or text.
