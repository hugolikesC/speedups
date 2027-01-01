# Automatic literal promotion on complete regular expressions

Can one compiler improve ordinary searches when it receives only a raw Python regular expression and flags? The primary comparison is **series on ordinary input across all paired slots**, separately on CPython 3.13 and 3.15. Keep every fallback. Report cold single-document and prepared scans separately. There is no selection step, trained policy, timing threshold or substitution of a new application for a failed one.

## Enrollment

The fixed roster has 99 independent application slots in spreadsheet order A through CU. Assign Boundary, Assertions, Control in that repeating order. Odd positions receive text and even positions receive bytes. Boundary begins with `\b`, `\B` or a multiline caret. Assertions begins with two to four consecutive positive or negative lookaheads or lookbehinds. Both target a following nonempty ungrouped case-sensitive literal. Controls target ordinary patterns such as a leading capture, no leading test, absolute start or case-insensitive matching. Record shape and type deviations and keep the original assignment.

Freeze the sources listed in `trial.SOURCES` together with the SHA-256 of every `CODE/workload.py` or a missing slot. The enrollment command only hashes the application files. Publish the resulting `sources.json` before inspecting or running those applications. No reseeding. For i starting at zero concatenate ASCII `auto-regex/seed/{i}/` with the canonical JSON bytes of the manifest body, without its checksum envelope. Use the SHA-256 digest as a big-endian integer modulo 2,147,483,647 plus one. Take the first two distinct values excluding the visible examples 1 and 2. Canonical JSON here uses sorted keys, ASCII escaping, compact separators and no trailing LF.

Each trusted module exposes a stable ASCII kebab-case `label()` of at most 80 characters and `cases(seed)`. The latter returns an ordered plain dict with keys `ordinary` and `adverse`, each mapping to a tuple `(source, flags, docs)`. Generate twice. Require exact agreement, one pattern and flags across the four jobs, and different first documents across seeds for each traffic type. A missing or rejected application stays in the record with its status. An optimizer error or any disagreement with the admitted reference aborts the run.

## Admission before timing

- Use plain `str` or `bytes` throughout a job, a source of 1–384 units and plain integer flags limited to the bits of `re.M`, `re.S`, `re.A` and `re.I`.
- Require a plain tuple of 1–64 complete documents totaling 16,384–65,536 characters or bytes. Require 1–1,024 matches, all nonempty. The first document must have 1,024–8,192 units and 1–256 matches. When the independent scanner identifies a plain prefix, admit at most 16,384 starts across the stream including overlaps.
- Use a restricted finite grammar with at most six captures. Allow grouped alternatives, optional groups and greedy single-atom counts with upper bound at most 128. Up to four initial simple lookarounds have bodies of at most 96 source units each. The ordinary compiler checks lookbehind width. Exclude nested lookarounds, top-level alternation, backreferences, unbounded counts, inline flags and other unsupported syntax.
- Check each initial lookaround body and the remaining expression separately. Include all start offsets in every document and in the first document truncated halfway. If the product of the number of paths, source length plus one and number of offsets exceeds 4,000,000, walk finite greedy paths with the actual flags until success or exhaustion at each offset. Reject if this takes over 4,000,000 node visits for any one part. Check the consuming part again with an extra absolute end test at the four fullmatch windows, giving those four attempts a shared budget of 4,000,000. This conservative screen is for trusted applications. It can reject a cheap expression and supplies no general time guarantee.

## Methods, scope and exact replies

Direct uses `re.compile(source, flags)`. Auto uses the frozen `literal_first.compile_auto(source, flags)`, including ordinary validation, the decision, any second compile and any fallback. Neither method sees enrollment labels, prefix hints, success counts or positions. Both collect every native `finditer` match, in order, as a tuple per complete document. Retain the nested tuples through the end of the measured call.

| Stage | Included in each measurement |
| --- | --- |
| once | Compile from an empty regex cache and scan just the first document. |
| series | Compile from an empty regex cache and scan all documents in order. |
| ready | Scan all documents using a pattern compiled immediately before the interval. |

Use one process per build on the same host. Visit slots in spreadsheet order, then seeds in derivation order, ordinary before adverse per seed and stages in the table order. Keep garbage collection enabled, collect once before each stage, purge the regex cache before every pass of either method and collect generation zero just before starting the clock. These preparations, imports, generation, admission, reference work, signature creation and final reply release are outside `perf_counter_ns`. Cold calls drop their local pattern reference before stopping. The regex cache and match objects can still retain compiled patterns. The process, source strings and documents are reused.

For each job and stage, run both methods once to warm up and eight more times each. Sort method names by the SHA-256 of canonical JSON `["CODE/seed/traffic", stage, tag, method]`. Use `"warm"` for warmup then 0, 1, 2, 3 for four blocks. Follow each scored block order immediately with its reverse. Save warmups but exclude them from calculations.

After every pass, check document identity, full match text, all group spans and values, named groups and numbers, and last matched group against independently compiled Direct. Also compare flags, capture layout, `finditer`, `search`, `match` and `fullmatch` in four bounded windows of the first document. A rewritten pattern can have different source spelling. Store type- and length-framed input and reply digests for replay.

## Reporting

Pair an application only when both builds have all four jobs with the same label, patterns, inputs and reference replies. List all exclusions. For each build, stage and traffic type show all jobs and each assigned family. Use the sum of the fourth and fifth sorted scored durations as the exact doubled median. Ratios divide Direct by Auto. Report equal-job geometric means, extremes, strict wins, ties, losses, sums of medians and ratios of those sums. Show individual losses. For prepared scans also set unchanged-source ratios to one in a separate sensitivity calculation.

Count applications with strict ordinary wins at both seeds on both builds, then those also within twice Direct on all four adverse jobs. Adverse outcomes never enter an ordinary average. This finite mix of authored applications, shared seeds, builds and host cannot establish a universal speed gain. The optional replay of earlier guarded-marker applications has a separate manifest, methods applied to old inputs, separate timings and no influence on this comparison.
