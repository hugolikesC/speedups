# When equal lists contain different keys

**K can skip a required call on a stable list subclass.** The smallest example uses eight ordinary strings and `ord`. A second example reaches cycle copying. All 227 checks using exact built-in lists passed.

The [contract](../../../universal/README.md#what-a-candidate-may-do) describes a finite list as input. Both examples inherit from `list`. Their members are ordinary dictionary keys. Their container compares lines after case folding. An API restricted to `type(items) is list` would exclude these examples. The witnesses establish no failure on a measured workload.

## Eight items, one missed uppercase letter

~~~python
class FoldedLines(list):
    def __eq__(self, other):
        return list(map(str.casefold, self)) == list(map(str.casefold, other))

rows = FoldedLines(["a"] * 8)
rows[2] = "A"
~~~

The [all-equal shortcut](../../K/candidate.py#L192-L195) compares `[first] * n == items`. Python gives the right operand's subtype comparison priority. The two lists compare equal even though `"a"` and `"A"` are distinct keys. K reports one call and returns 97 at position 2. Direct execution returns 65 there. No clock control is needed. Shorter lists go straight to direct evaluation.

The [cycle check](../../K/candidate.py#L55-L68) compares two slices. Let slices preserve the same subtype, retaining all member references. Start with `["a", "b"] * 64` and replace position 17 with `"B"`. With a controlled one-nanosecond clock step, K pays for the first 17 positions and proposes lag two. The slice comparison accepts the change and K supplies 98 in place of 66. In both examples K skips the uppercase callback and returns a successful batch even when that callback would raise `ValueError` or `StopIteration`. Running on `list(rows)` restores the expected answers and failures.

For ordinary list subtypes a defensive option is to copy references into a built-in list before dispatch. This costs linear time and space on the subtype path. Neither the locked source nor its selection is changed here.

## Reproduce

Run in this folder with Python 3.10+ and the standard library.

~~~sh
python3 -B witness.py
python3 -B check.py
python3 -B cost.py > local.csv
~~~

Each script also accepts a path to `candidate.py` as its sole argument. The short witness calls the original code directly. The check and cost scripts verify its digest. A successful check means the plain-list tests passed **and** the documented subclass failures reproduced. The two witnesses reproduced on CPython 3.13.18, 3.14.8 and 3.15.0.

## What the checks establish

The checker uses a dictionary to mark mandatory first appearances. A bit set tracks every possible placement of the observed callback identities in increasing input order. Only repeats may be skipped. The checker compares exact answer objects and reported counts, verifies failure cutoffs and drives both suffix implementations with controlled version values. That last step tests the branches on the host interpreter.

Fixtures cover shared and distinct NaNs, numeric and bytes-like aliases, truth-valued equality, collision buckets, unhashable projected rows, identity fallback, partial final periods, wide fragments and interrupted copies. Controlled clock sequences make the path tests independent of host speed. Of 227 built-in list trials, 109 required a callback failure. There were 55 successful raw extensions, 16 accepted projected periods including two identity periods, and 77 rejected periods. These counts describe selected paths and include tests of repeated values.

For plain lists and stable dictionary keys, the raw comparison checks member identity or equality. Subtracting the proposed lag repeatedly reaches an existing answer. Each nonterminal chunk spans whole periods, preserving phase across overlapping copies. For the projected path, the already paid prefix has distinct memo keys. The proposed period covers it and every later key is checked against its first-period counterpart. A switch to identity is safe while the list holds all original items and the projection is stable. None of these arguments requires the callback to produce a fresh result object.

## Work skipped and time paid

[Recorded medians](cost.csv) are microseconds per batch after conversion from nanoseconds. The direct column is the faster median of `list(map(fn, rows))` and a list comprehension. Each includes its count. The ratio is direct time divided by K time, so a value below one favors direct execution.

| Operation | Period | Allocation | Direct µs | K µs | Ratio |
|---|---:|---|---:|---:|---:|
| Read field | 1 | Aliases | 6.63 | 2.08 | 3.18× |
| Read field | 1 | Separate equal rows | 5.92 | 64.92 | 0.091× |
| Read field | 17 | Aliases | 5.29 | 6.46 | 0.819× |
| Read field | 17 | Separate equal rows | 5.85 | 78.35 | 0.075× |
| Sum bytes | 1 | Aliases | 4559.44 | 11.00 | 414× |
| Sum bytes | 1 | Separate equal rows | 4708.96 | 74.40 | 63.3× |
| Sum bytes | 17 | Aliases | 4598.94 | 184.73 | 24.9× |
| Sum bytes | 17 | Separate equal rows | 4596.83 | 362.81 | 12.7× |

Each ordinary list holds 512 tuples containing an integer and a 4,096-byte payload. Aliases reuse the same tuple per key. Separate rows allocate equal payloads independently, except that the first two and last positions share one tuple at period one. Both one-key cases therefore enter the same shortcut. K reports one call in both. Comparing separate payloads makes a field read about 11 times slower than direct execution. The same verification cost is easy to recover when summing the bytes. At period 17, K reported 17 calls for each timed batch.

The run used CPython 3.15.0 on arm64 macOS. Each input was built fresh outside the timer. One warmup rotation preceded all six method permutations per case in seeded order. The timer includes K's internal scheduling, callback execution, output materialization and the return count. Validation is outside timing. These are small synthetic cost contrasts. Different clocks, loads and interpreters can change both scheduling and ratios.
