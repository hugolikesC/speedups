# When an edited answer changes

**Verdict.** Checking the previous answer is a useful niche optimization. It transfers to unrelated programs with cheap local proofs and stable answers. On 32 moving alarms every answer changed. The check added work to every scan. Retaining the differences uncovered by the check reduced logical accesses from 68,704 for a direct pass on every revision to **4,544** including setup, edits and output writes. Neither method needs a persistent index.

## A new contract

An owned, fixed-length list contains immutable records. A pure Boolean predicate tests each adjacent pair. Return an immutable tuple of the right endpoints of all matching pairs in increasing order, starting at index 1. Examples are event timestamps separated by more than 15 minutes, signal crossings from below 60 to at least 60, and boundaries between categorical runs. The caller supplies every replacement in dictionary order. Keys must be valid list indices. Keep the current rows and previous answer.

**Direct** commits the edits and scans once, carrying the left record forward. It reads exactly n records per solve. All methods reuse the answer on an empty edit. **Local** uses the reviewed certificate policy. For a replacement at i, compare the old and proposed truth values at i and i + 1 when present. Consult both neighbors through the complete patch. This costs at most six probes, one edit pair, three records and two lookups. Only these predicates can change. Their truth values determine the ordered answer uniquely. The policy admits a batch of k edits only when 12k ≤ n and falls back on a negative index or a failed check.

**Fused** is an independent competitor. It checks both incident pairs while committing each single replacement. This needs at most three extra record reads per edit. It declines if 6k > n and rebuilds once if any intermediate predicate changes. It safely handles aliases by normalizing negative positions. Changing labels (0, 1, 2, 0) to (0, 2, 3, 0) from left to right temporarily removes a boundary that the next edit restores. Checking each edit against the original in isolation can even give the wrong answer. In (0, 3, 3, 0) each individual replacement preserves all three original boundaries while their combination removes the middle one.

## One improvement

**Repair** retains the positions that flipped an odd number of times during the fused check. A changed predicate toggles one bit in a sparse dictionary of 32-bit words. Zero words are removed. Each predicate's successive Boolean differences cancel in pairs, even for adjacent edits or two keys for the same slot. After every edit has been checked, an empty dictionary proves the old result still holds. Otherwise enumerate the remaining bits in ascending order and compute the symmetric difference with the prior tuple in one merge. Matching positions disappear. New positions are inserted in order. The algorithm never modifies a returned tuple.

Reserve 3k record reads from a budget of ⌊n/2⌋. Reserve three more units per toggle for a dictionary read, a write or deletion, and eventual release. Exhaustion stops the check and triggers one full solve after committing the remaining edits. For a nonempty mask let m be the old answer length, r the net number of flips and w the span from the first to last word touched, including holes and canceled positions. Merge only if m + r + w ≤ n. Otherwise scan. Thus after setup at most ⌊n/2⌋ discovery and maintenance accesses precede at most n scan or merge accesses. Output writes and common edit commits are separate. The mask holds at most min(2k, ⌈n/32⌉) live words and is discarded after every call. For distant edits scanning holes can still cost a linear number of word lookups.

This extends a certificate only when individual failed conditions identify repairable parts of the answer. A changed travel time can invalidate many other shortest distances. The local patch proof does not extend to those distances. Symmetric difference, bitmaps, incremental maintenance and validation of existing answers are established techniques.

**Reserve** is a conservative variant. Enable masks only when 18k ≤ n, since there are at most 2k toggles and 3k + 3 × 2k = 9k. Otherwise use Fused. Both policies decide online.

```python
from collections import Counter
from independent import scan, stream

signal = [0] * 64
signal[20:25] = [1] * 5
def risen(a, b):
    return a < 1 <= b

def full(rows):
    return scan(rows, risen)

old = full(signal)
new = stream(signal, old, {20: 0}, risen, full, Counter(), repair=True)
assert old == (20,) and new == (21,)
```

## Evidence

Run `python3 -B independent.py` with Python 3.10 or later. Each trace starts cold with 2,048 records and returns 33 complete replies, one initial and 32 updated. Every supplied edit changes a record. All policies start with the same one-pass solve.

The table reports the script's `all` column. It charges one unit per scan or discovery read, edit-pair visit, dictionary lookup, write, deletion or mask-entry release, plus one per old result position consumed, changed bit extracted and new output position written. It includes the commit pair and write for every edit. The `work` column omits common commits and output writes. Counters for predicate calls and merge comparisons are separate. Hashing internals, scalar decisions, allocation constants, bit arithmetic and the test harness are outside the counts. These are work measurements, with no timing claim.

| Trace | Edits per update | Direct | Local | Fused | Repair | Reserve |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| sessions | 8 | 69,119 | 4,127 | 3,359 | 3,359 | 3,359 |
| wide | 200 | 81,407 | 81,407 | 34,079 | 34,079 | 34,079 |
| alarms | 1 | 68,704 | 68,832 | 68,768 | 4,544 | 4,544 |
| mixed | 120 | 76,320 | 76,448 | 76,384 | 23,552 | 76,384 |
| relabel | 64 | 74,848 | 18,528 | 74,944 | 16,480 | 16,480 |
| late | 170 | 144,959 | 177,535 | 161,247 | 160,509 | 161,247 |
| early | 170 | 144,959 | 145,087 | 145,023 | 160,509 | 145,023 |
| reverse | 20 | 89,984 | 90,112 | 90,048 | 50,232 | 50,232 |
| burst | 120 | 82,344 | 82,472 | 82,408 | 107,616 | 82,408 |

**Stable answers.** Sessions corrects eight timestamps per update without changing session gaps. Wide corrects 200, beyond Local's admission limit of 170. Fused still certifies every update. Relabel shifts both tags of 32 adjacent pairs. Local sees the entire batch and certifies all 32 updates. Fused sees transient equalities and rebuilds every time. Repair cancels the flips.

**Changed answers.** Alarms moves one rising edge by one sample in each update. Repair spends 2,048 initial reads, 96 local reads, 128 mask accesses for changes, 32 releases, 32 word reads, 64 bit extractions and 1,024 previous-result reads. These sum to 3,424. The 64 commit accesses and 1,056 output writes bring the total to 4,544. Predicate calls drop from 67,551 to 2,175, with 622 additional merge comparisons. Reverse inserts 20 isolated labels per batch in descending order. Repair keeps all 32 answers ordered without sorting the edits.

**Same edits, different order.** Late changes one boundary-producing label after 169 harmless replacements. Local uses 1,018 probes before each failed check finishes. Early reverses precisely the same batches, with four probes before each fallback. The final records and all replies agree. Nearly every position appears in the output. Direct beats every reuse policy here by the table's measure.

**Same batch size, opposite choice.** Burst toggles 120 isolated labels in a sliding window. Repair reserves 360 reads, leaving room for only 221 of 240 toggles. All 32 attempts fail. Reserve avoids that loss. Mixed moves the same alarms as before with 119 harmless corrections per update. Only two positions flip, so Reserve forfeits most of the savings.

On nonempty updates a hit saves n plus the output length. A merge saves n − (m + r + w). Subtract all discovery and mask maintenance accesses, including failures, to get the net saving over Direct. Keeping the prior tuple costs up to n − 1 slots if the caller would have discarded it. Changed dense answers alone can require linear output writes.

## Checks

Each reply is compared with a fresh enumeration of adjacent pairs. The tests verify committed records, preserved batches, retained replies, exact ordering and the access caps. They cover 729 ordered replacements of three adjacent ternary labels, first and last positions, word boundaries, holes, empty input, negative aliases and seeded edits at six sizes. The standalone Local path implements the reviewed interface. To check it against the original when the reviewed `experiment.py` is available on the import path, run

```sh
python3 -B -c 'import experiment, independent; independent.main(experiment)'
```

The reviewed function and standalone version agreed on all nine trace counters and answers. A further 90 revisions of the original dispatch, wrapping and travel applications passed independent checks by priority buckets, line fitting and repeated relaxation. I found no incorrect replies in these tests.
