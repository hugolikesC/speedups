# What does a skipped call cost?

These are targeted tests of the locked K policy after selection. They compare it with the original E, T and two direct loops. The generated cases deliberately expose costly keys. They measure possible slowdowns on these inputs. Their frequency in ordinary programs is unknown.

Run from the repository root with Python 3.10 or later. Only the standard library and the published sources are needed.

```sh
PYTHONHASHSEED=280173 python3 -B benchmarks/confirmation/verification/J/stress.py --check-only
PYTHONHASHSEED=280173 python3 -B benchmarks/confirmation/verification/J/stress.py --json > stress.json
python3 -B benchmarks/confirmation/verification/J/stress.py --report stress.json
```

Omit `--json` for an immediate table. Pass `--root PATH` to point a standalone copy at the repository. The default seed is 42613.

## Three new tests

**Hashing behind a projection.** `projected_hidden` uses exactly the `hidden_width` generator and function from the [earlier byte test](../../../map-stress/FOLLOWUP.md). Its only change is the identity key function. The same 27 valid 4 KiB records share one value, and 94 distinct 128 KiB records fail a cheap first-byte check. K can index raw bytes by a small fragment. A projection disables that shortcut even when it leaves every key unchanged. Comparing the two rows reveals how much that choice can cost. Check individual samples because the initial timings can also trigger a direct exit.

**Equality without hash collisions.** `image_ids` extracts the second tuple field, a channel number. Eight separate copies of one 512 KiB snapshot each accompany channels 0 through 31. The sequence repeats once. There are 512 tuples and 32 distinct keys. The audit verifies that distinct keys have distinct hashes and adjacent sweeps use separate byte objects. Reusing the first sweep by checking a lag of 32 compares 480 pairs of equally valued snapshots, covering 240 MiB of logical comparisons. This conditional count describes the work of that shortcut. It does not measure memory traffic. Direct extraction never examines the bytes.

**Collisions after a clean start.** Let `P = sys.hash_info.modulus` and `R = P × 2⁵¹²`. In `late_squares` the first 160 inputs are `(R+i)²` for `i` starting at one. The remaining inputs through `i = 640` are `R² + 2Ri + P`. Each of these later inputs lies above its corresponding square by `P−i²`, strictly between zero and the distance to the next square. Every integer square root is therefore `R+i`. All 640 answers differ. The first 160 hashes are distinct and the final 480 equal zero, giving 114,960 unordered pairs of distinct colliding keys. If K completes its 16- and 96-item blocks after paying for one or 17 initial calls, it has seen 113 or 129 clean keys. A subsequent 512-item block can leave at most 15 items. Measuring that block’s cost comes too late to avoid its comparisons.

## Reading the results

The ten [older controls](../../../map-stress/README.md) include profitable reuse, cheap work, wide integers, early collisions, a matched plain and partially colliding pair, and the original byte-record pairs. `direct` uses `list(map(...))` and `tight` uses a comprehension. The table reports median elapsed microseconds. `K/loop` divides K’s median by the lower of the two direct medians. Above one means a slowdown. `hash` is the largest group of **distinct** keys sharing a hash. `K calls` gives the observed count or range across timed samples. Read absolute times alongside ratios, especially for short direct loops.

A new run checks the five source digests. An untimed pass verifies values, exact result types, original input order, first representatives and actual callback counts. Repeated references to one object are indistinguishable in a trace. The clock can produce different choices under instrumentation. Each timed call gets fresh inputs without a prior hash or comparison pass. Timing includes setup, key operations, evaluations and output construction. Timed call counts come from each method and must fall within the legal range. Input generation and validation are outside the timer. Two warmups precede ten rounds balanced by position and immediate predecessor. JSON retains each duration and call count along with the order, source digests and separate audit counts. `--report` checks the recorded method digests and sample structure without rerunning calls. Use `--check-only` to audit the current sources.
