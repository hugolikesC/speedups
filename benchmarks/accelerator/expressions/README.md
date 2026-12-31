# Sum a formula while filtering combinations

Imagine planning train connections with a rule that the first train must arrive before the second leaves. The connection must be at the same station as a third service. You want a count and a total for each route. The routine processes a tree of individual comparisons, with one parent link per new table. It can mix time thresholds, equality conditions and independent options. A rule requiring two conditions on the same new table is outside this particular interface.

[Short report](SUMMARY.md) · [6,720 calls](RESULTS.md) · [Reserved applications](new) · [Bicycle example cross-check](bikes.py)

Across 72 reserved jobs the selected method was 6.86× and 7.25× as fast as the reference. Both passes showed a win on all 48 medium and large jobs. Small jobs missed the twofold target. Another finalist won more individual jobs and took slightly more time overall.

## Inputs and outputs

Each of one to eight tuple tables has zero to 16,384 rows. A row consists of four plain integers. Select one physical row from each table. For child table i, edge `(p,a,op,b)` compares field a of an earlier row p with field b of the new row. Field numbers range from zero to three. The comparison is always parent on the left. Use `==`, `!=`, `<`, `<=`, `>`, `>=` or `*` for no filter. Every edge must hold. Group by the specified field on the root. Return a sorted tuple of (label, number of selections, sum of the formula) for every matched group. A sum of zero can accompany a positive count.

The formula uses plain integer literals, field references `("col", table, field)` and binary arithmetic `(op, left, right)` with addition, subtraction and multiplication. Both table fields and literals are bounded by one million in absolute value. Allow at most 95 nodes and depth 32. Count terms before collecting duplicates, with one per leaf, addition of counts for sums and differences, multiplication of counts for products. The limit is 64 terms. All answers are exact Python integers.

```python
from model import oracle

arrivals = ((7, 4, 10, 0), (8, 4, 11, 0))
departures = ((9, 2, 0, 0), (10, 3, 0, 0))
fare = ("*", ("col", 0, 2), ("col", 1, 1))
job = ((arrivals, departures), ((0, 0, "<", 0),), 1, fare)
assert oracle(*job) == ((4, 4, 105),)
```

A possible speedup comes from summing possible child values once for each attachment key. For equality, look up one subtotal. For a less-than comparison, use a cumulative sum over sorted keys and subtract the excluded part. A formula can use several fields from one row, so multiply them before summing over rows. The [reference](model.py) repeats this procedure for the count and for every distributed term. The two selected engines share more of the work among terms.

## Check and reproduce

```sh
python3 -IBS -bb check.py --extra
python3 -IBS -bb screen.py measurements/development.jsonl --inputs
```

Run on a trusted checkout from this directory with Python 3.10 or newer. The checks compare 24 algorithms with enumeration on 500 seeded jobs and [192 targeted examples](challenges), including ties, repeated rows and mixed comparisons. A separate test uses a known result over 2⁹⁶ choices. All 24 [development applications](applications) are also tested at four sizes.

## Fixed rules for transfer

In the [development readings](measurements/development.jsonl), each of 24 algorithms ran on every familiar generator at sizes 4, 384 and 3,072. Three shuffled blocks per job produced 5,184 measurements in CPython 3.13. Select the lowest sum of job medians, [AS](python/AS/README.md) at 71.162 ms, and keep the next method [BT](python/BT/README.md) at 72.427 ms as a comparator. The 1.265 ms difference concerns the entire set, not any one query.

The reserved manifest SHA-256 is `cc23aa1f92e19afe09cb112e0e0b567f7c7ac0b703ea641c932d0a1fbb7403b7`. Each line contains a raw file’s lowercase SHA-256, two spaces, a folder name, slash, filename and LF. Sort the 24 folder names in ASCII order. Within each folder take README.md, check.py and workload.py in that order. Verify this fingerprint before opening the new code. The new generators use the same brief as the original set and do not constitute an outside replication.

* Use the [pinned schedule](confirm.py). Run each familiar and reserved generator at sizes 4, 128 and 8,192. Keep those two groups separate. Report each size as well as the total.
* Compare AS against BT and the per-term reference. On size-four jobs also run the direct exhaustive calculation. Record seven complete calls per method in shuffled blocks, then reverse both file order and each file’s call order in a second pass. Use CPython 3.13 followed by 3.15.
* Include planning, comparison indexes, arithmetic and the final grouped result. Exclude imports, input creation, starting Python and answer validation. Do not retain a plan or index across calls. The interpreter and data may be warm. This tests the first calculation on in-memory tables.
* Require full exact matches and report ratios of summed job medians plus wins and losses. A twofold gain must hold against the per-term reference at each reserved size and in both passes, with aggregate parity or better against BT and no individual reserved job more than 10% slower than the reference. List counterexamples to any failed criterion. Time no large exhaustive loops and never substitute extrapolations for measurements.

## Audit or repeat

The [selection commit](https://github.com/hugolikesC/speedups/commit/8bdae9fcaf1c215f7d9cd447439f8db0cec5a6b6) contains the manifest digest and decision rule. The offline check validates schedules, answers across passes, the ranking, the reserved manifest and generated results. Add `--inputs` to recreate the inputs and answers as well. Neither check recovers the original state of the machine.

```sh
python3 -IBS -bb audit.py verify
python3 -IBS -bb audit.py verify --inputs
python3 -IBS -bb bikes.py
python3 -IBS -bb check.py --extra --folder new
```

The bike calculation ignores the expression tree and rederives the prices from the specification of one application. To rerun all the comparisons, use fresh files and keep the output separate from the recorded measurements.

```sh
out=$(mktemp -d)
python3.13 -IBS -bb confirm.py 1 "$out/expr-1.jsonl"
python3.15 -IBS -bb confirm.py 2 "$out/expr-2.jsonl"
```
