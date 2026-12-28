# Relabeling packed results after a splice

An edit can change every later state without requiring the application to
run every later transition again. This trial asks when one byte translation
of the previous answer gives the exact new suffix.

## Contract

`direct`, `strong` and `optimized` accept the same tuple
`(tag, initial, original, edits)`. The source is a byte string. Each edit
`(a, b, insert)` in the edits tuple replaces the current half-open range
`[a, b)` with another byte string. Bounds must be valid at that step. The
answer is a tuple of immutable byte strings, first the initial scan and then
one full scan per edit. Each byte is the state **after** the corresponding
token. Empty streams, insertions, deletions and no-ops are legal.

| Tag | State and input | Update |
|---|---|---|
| `week` | Weekday 0–6, task duration 0–255 days | Add days modulo seven |
| `tile` | Orientation and local command 0–7 | Compose the current orientation with the local one on the right |
| `duty` | Four-person roster and handover mask 0–15 | Toggle the indicated people |
| `peak` | Previous peak and sample level 0–15 | Keep the higher level |

Tile code `4f + r` means reflect if f is one, then rotate by r quarter turns.
A reflected frame reverses the direction of the next local turn. Commands
1 then 4 from identity finish at 5, while 4 then 1 finish at 7.

For example, with Monday numbered zero, the first job below starts on
Friday. Lengthening the first task moves both later completions by two days.

```python
from trial import optimized

job = ('week', 4, bytes([1, 2, 7]), ((0, 1, bytes([3])),))
assert optimized(job) == (bytes([5, 0, 0]), bytes([0, 2, 2]))
```

## Method

Each scan is an associative product with a small finite set of possible
suffix products. For state s, form a row giving the result of applying each
possible product t to s. Read the old boundary state u just before b from
the saved trace. Scan the insertion from the state just before a to get v.

An unchanged suffix prefix with product t used to emit row u at t. It must
now emit row v at t. Build a translation from row u to row v and verify that
translating the whole old row gives the new row. This covers all possible
suffix prefixes, independent of shifted indices. Cache successes and
failures per state pair for this job only.

When all rows are injective, the mapping always exists. The packed answers
then suffice without maintaining an editable copy of the input. Otherwise
keep the source and rescan when the mapping fails. For example, after
lowering a peak of 5 to 2, later samples 1 and 4 previously both emitted 5
but must now emit 2 and 4. The adverse job repeatedly lowers an early peak
and forces this fallback.

## Controls and costs

Direct rescans the edited bytearray. Strong keeps the valid prefix, scans the
insertion and reuses the old suffix if the boundary states match. Otherwise
it rescans the suffix. For the first three applications unequal states cannot
converge under a common suffix. All versions use the same scan kernels,
including built-in accumulation where applicable.

With S states, row construction and injectivity checks take O(S²) work
and space. Each new boundary pair costs O(S + 256) work and at most a
256-byte table plus dictionary overhead. At most S² pairs are retained.
Successful repair scans only the inserted tokens, then translates the suffix
in bulk. Translation, slicing, joining, and any shifts of retained input still
cost linear byte traffic. All complete answers remain live. Small jobs,
frequent fallback or large state spaces can erase the benefit. This method
requires a valid product representation of suffix effects.

## Replay

Run `python3 -B check.py` with Python 3.10 or newer. The checks compare full
results to scalar scans, use corner permutations for tile orientation, cover
all boundary-state pairs, and exercise both seeds and additional splices.
`trial.cases(seed)` supplies the four jobs in the order shown above.
