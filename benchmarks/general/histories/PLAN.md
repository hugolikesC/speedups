# Source history protocol

## Inputs

Use only the 58 versions of `tools/verify.py` in the
[public project history](../../splices/project/README.md). The loader pins
the fixture, filters the records by path before parsing, reconstructs
every complete byte string in order and checks its original content
digest. Exclude loading and reconstruction from all measurements.
No compared method gets a splice, a digest, a revision label or access
to later answers. The first call already receives the complete first
revision. A separate ranking comparison explicitly supplies score
changes instead of bytes.

Use all versions once in order per pass. The total is 555,097 bytes.
Keep the package source, driver, checks, reporter, fixture and this plan
fixed across interpreters. All responses must agree exactly with
independent checks, including integer types and the order of ties.

## Byte summaries

Compare three ways to answer a question at each complete snapshot.

| Job | Direct | Builtin | Package |
| --- | --- | --- | --- |
| linefeeds | bytes.count of LF | Number of LF-separated pieces minus one | SnapshotReducer with bytes.count and addition |
| keywords | One regular expression and Counter | Same matches with list.count per word | SnapshotReducer with Direct plus boundary state |

The keyword output has 14 integers in this order.

~~~text
if elif else for while try except raise return def class with and or
~~~

Count whole ASCII words only. A word is a maximal run of letters,
digits and underscores. The experiment counts text in strings and
comments as well. It makes no syntax or control-flow inference.

To join two byte fragments, only a final word touching the left
fragment's end and an initial word touching the right fragment's
start can change. When both exist, remove their two contributions
and add the contribution of their concatenation. Keep the outer
fragments capped at seven bytes, one more than the longest keyword.
A word reaching the cap cannot match even after further extensions.
The summary also records whether the entire fragment is one run
of at most seven word bytes, including the empty case. That permits
correct outer-edge propagation under arbitrary cuts. The comparison
returns only the counts. An independent reference splits at non-word
bytes and tallies complete runs.

Record bytes submitted to the scan callback and scan and merge counts
in an untimed pass. These exclude comparisons, search and tree costs
that the timed package call must pay.

## Ranking

Report the first eight IDs by descending integer score, with the smaller
ID first on ties. Use two stable ID spaces.

- **Vocabulary** assigns consecutive IDs to the lexicographically sorted
  distinct ASCII words in the first snapshot, excluding words starting
  with a digit. Every score is that word's current occurrence count.
  A vanished word scores zero. New words never get IDs. Initial vocabulary
  construction belongs to the timed full-input and discovery methods.
- **Rows** assigns IDs 0–127 to positions in a fixed editor view. The
  score is the length in bytes of that LF-separated row, excluding LF.
  A trailing LF creates an empty row. Missing positions score −1.
  Later rows are outside the view. A position keeps its ID when an
  insertion shifts the text occupying it.

The reference counts words by splitting at non-word bytes, calculates
widths from LF positions and sorts explicit pairs of negative score and
ID. It independently derives replacements in ascending ID order.

Use three different input and output boundaries for each ranking.

1. **Complete** starts with successive whole byte strings. Direct sorts
   IDs by score, Builtin uses heapq.nlargest, and both can reuse a reply
   if the entire score vector is unchanged. Package compares consecutive
   score vectors, constructs the replacements and runs checked TopK.
   The controls can use the vectors directly.
2. **Supplied** starts with the initial score tuple and 57 batches of
   replacement pairs. The actual changes come from the independent
   reference. Direct and Builtin maintain a score list and reuse the
   current answer on empty batches. Package runs TopK on the supplied
   changes. The controls trust these valid inputs. TopK pays for its
   validation. No score extraction or discovery is charged here.
3. **Discovery** starts from full snapshots. Scores outputs all complete
   score vectors. Changes outputs the first vector followed by changed
   pairs. Charge extraction and materialization in both. Report the two
   durations separately because their outputs differ. These diagnostics
   do not estimate ranking time by subtraction.

## Measurement and reporting

Use ordinary GIL CPython 3.13 and 3.15 with PYTHONHASHSEED=280173.
Run one interpreter at a time. Every pass starts with fresh state.
Warm up each method once, then score six passes. Use all six orders
for the three-method comparisons, ordered by the SHA-256 of the job
name and permutation in compact JSON. For discovery repeat the
two orders three times. Each method gets equal turns in each position.

Collect generation zero before each pass. Start perf_counter_ns before
constructing the stream. Record through receipt of the first answer
and through all revisions and stream release. Hold the complete replies
through the stop. Check all answers outside the clock. Stop on mismatches,
invalid clocks or broken pins. Keep the warmup and all raw durations.

Report each job and interpreter separately. Double the median exactly
by summing the third and fourth sorted nanosecond durations. Compare
each control median with the package, including the lower control
median per job as a hindsight comparison. Above one favors the package.
Identify every strictly faster control using unrounded medians.
The complete sequence from bytes is primary. The comparisons share one
file history and are unsuitable as independent population samples.
