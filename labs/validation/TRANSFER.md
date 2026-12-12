# Does JSON validation reuse transfer to a festival calendar?

**The published validator sped up small moving edits by 4.90× against
a specialized full decoder. The gain nearly vanished when those edits
accumulated.** A separate rolling implementation handled cumulative
edits well but lost to an event cache when insertions shifted positions.
A single ordinary calendar and an entirely new program favored the
plain decoder.

[transfer.py](transfer.py) generates the data locally. The application
asks whether each complete UTF-8 program is valid. It needs no decoded
object or cross-event checks. The schema describes an array with one
through 384 events. Each has a title, ID, room, status, tags and a nested
time slot. Optional notes and ticket objects vary by event. Titles
include several scripts, punctuation and emoji. The field order and
record widths vary. Validity does not imply unique IDs, available seats
or the absence of scheduling conflicts.

## Complete-run CPU milliseconds

The table gives medians of six runs on an arm64 Mac with Python 3.15.3.
Each run starts with a new decoder or validator, includes construction
and all learning, and runs through the entire sequence. There is no
untimed training prefix. The order rotates so each method starts once.
Input generation, fresh byte copies, output comparisons and collecting
statistics fall outside the timers. The [raw data](result.json) also
records wall time and time through the first decision.

Case | Rows | Invalid | Plain | Whole LRU | Published full | Published | Event LRU | Rolling
---|---:|---:|---:|---:|---:|---:|---:|---:
cold | 1 | 0 | 0.880 | 0.909 | 1.093 | 1.101 | 1.081 | 1.069
small | 24 | 0 | 0.332 | 0.343 | 0.432 | 0.447 | 0.137 | 0.122
fixed | 24 | 0 | 21.012 | 21.281 | 25.088 | 3.877 | 3.175 | 1.601
moving | 24 | 0 | 19.639 | 19.980 | 23.507 | 4.007 | 2.897 | 1.782
cumulative | 24 | 0 | 20.424 | 20.784 | 24.372 | 19.987 | 3.042 | 1.510
resize | 24 | 0 | 20.136 | 20.693 | 24.120 | 25.145 | 2.883 | 14.553
new | 24 | 0 | 19.962 | 20.974 | 24.780 | 25.065 | 24.884 | 24.938
mixed-format | 24 | 0 | 20.965 | 21.424 | 25.105 | 25.705 | 16.060 | 15.409
damaged | 24 | 11 | 16.515 | 17.241 | 19.270 | 15.304 | 8.541 | 7.068
replay | 24 | 0 | 21.201 | 3.723 | 24.921 | 3.156 | 2.838 | 1.631

The main sequences each contain 24 programs of 192 events, roughly
40 kB per program. The cold test is a single one. The small test uses
three events per program. All complete byte strings within a sequence
are distinct except in the replay case, which cycles four inputs.

- **Plain** is an independently written, schema-specific full check over
  a reused standard-library JSON decoder. It rejects duplicate decoded
  keys, invalid UTF-8, invalid numeric spellings and nonfinite values.
  Decimal parsing preserves boundary values, including the rule that
  `1.0` is an integer but `true` is not. The closed schema bounds accepted
  structures well below the general decoder's depth limit.
- **Whole LRU** adds an exact-document cache to Plain. Its capacity is
  the smaller of 1,024 and the number of largest documents in a sequence
  fitting 1.5 MiB, with at least one entry. Sizing uses lengths outside
  the timer. The published default allows 1 MiB of whole rows and up to
  512 KiB of layout text.
- **Published full** calls the unmodified `Validator` with reuse disabled.
  **Published** uses its defaults. Both take the same closed schema.
- **Event LRU** caches 1,024 complete event bodies by exact bytes.
  **Rolling** adapts the grouped comparison in [CHALLENGE.md](CHALLENGE.md)
  to variable-length programs of nested objects. These are two specialized
  controls in this experiment, separate from the shipped validator.

The event cache is bounded by count. Rolling stores event frames and
copies of their groups, about 80 kB of payload after a standard calendar.
The measurements do not equalize total memory. The specialized methods
do not provide the general library's locking and streaming features.

## What changed

**Fixed and moving.** Every update changes two events relative to the
original program. Start times change, ticket data can change, and
occasional notes change width. Fixed edits use the same positions.
Moving edits use fresh positions and revert the earlier edits. Published
performed two full parses and 22 layout checks for both. In the moving
case it took 4.007 ms against 19.639 ms plain. Rolling took 1.782 ms
and the event cache took 2.897 ms.

**Cumulative.** The same moving edits now persist. After 23 updates,
46 events differ from the original. Published needed 18 full parses and
took 19.987 ms against 20.424 ms plain. Rolling checked 238 event bodies
and skipped 4,370, taking 1.510 ms versus 3.042 ms for the event cache.
That 2.01× advantage against a strong reuse baseline is smaller than the
13.53× comparison against decoding every time.

**Resizing and replacement.** Alternating insertions and withdrawals
shift event positions while other edits persist. The event cache needed
215 body checks and took 2.883 ms. Rolling checked 2,730 bodies and took
14.553 ms. With all events replaced, neither method reused any events.
Plain won at 19.962 ms against 24.938 ms rolling and 25.065 ms published.

**Formatting and damage.** Mixed-format alternates framed, compact and
indented arrays. Rolling and the event cache retried the full decoder
16 times each. The damaged run starts with two valid schedules, then
alternates 11 distinct malformed or schema-invalid updates with their
valid repairs. Rolling retried 11 times and took 7.068 ms against 8.541
for the event cache and 16.515 for Plain. Damage includes malformed UTF-8,
duplicate decoded keys, lone surrogate escapes, invalid numeric values,
a missing property, a bad day, a long title and broken syntax.

## Why the shortcuts are safe for this schema

The fast format begins with an opening bracket and line feed. Each
complete event is followed by a comma and line feed, except the last,
which ends with a line feed and closing bracket. A successful event split
checks every complete child under the same schema. Recombining checked
bodies and their exact separators accounts for every byte.

Rolling first compares groups of 16 framed events, then individual frames
in changed groups. It parses a changed frame independently and checks the
event-count bounds. A reused closing bracket must end the current input.
Only a complete successful pass replaces the reference. Any inconclusive
split or unmatched structure retries the full decoder. This argument
relies on independent event constraints. A global uniqueness rule or a
limit on summed ticket counts would need further validation.

Six methods also passed 125 separate probes each, including 66 rejections.
They exercise the 256-character numeric limit, exponent magnitude 10,000,
decimal boundaries, duplicate keys, surrogate handling, invalid edits at
group edges, array limits and appended data. The checks explicitly verify
that rejection preserves the rolling reference. Finite probes cannot
prove correctness for all inputs.

## Reproduce

Run in the validation lab with Python 3.10+ and the standard library.
The ordinary source files and the declared schema stay fixed. No personal
data or external services are required.

```sh
python3 -B transfer.py --check
python3 -B transfer.py --report result.json
python3 -B transfer.py --json > local-transfer.json
python3 -B transfer.py --report local-transfer.json --metric all_wall
python3 -B transfer.py --report local-transfer.json --metric first_cpu
```

If the script is in a separate directory, pass `--lab` with the path of
the published validation package. The saved run has seed 701249. The
module defining the published validator had SHA-256
`6212bca09d9c4b3703d748ae8d4dff889525ec4707b45f1f6d0c46dd17b8b0de`.
The measured workloads are synthetic and timings depend on the machine,
especially the small differences near parity.
