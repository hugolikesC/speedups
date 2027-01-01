# Deciding when eight steps are cheaper than analysis

**The experimental check cut a first call on eight distant steps from roughly a quarter of a millisecond to six microseconds. Direct Python took less than two.** The improvement comes from doing less work to choose an algorithm. The loop itself still runs.

[Short account](SUMMARY.md) · [Main tables](TABLES.md) · [Wider comparison](WIDER.md) · [Timing logs](measurements) · [Prototype](early.py)

## What an address tells us

Consider eight shelves in a warehouse whose first address is ten billion.

```python
def fee(first, stop, rate):
    total = 0
    for shelf in range(first, stop):
        total += shelf * rate
    return total


assert fee(10**10, 10**10 + 8, 2) == 160_000_000_056
```

A check that considers all the integers together sees a very large number. The only distance that matters for this loop is `stop - first`. The extra check can find that distance before the engine opens the source file. If the call is small, it runs the function once. Otherwise the released planner makes the decision.

## Results

The [original plan](PLAN.md) covers 24 programs using a relative stop and 24 using two endpoints. We ran the endpoint programs with two sets of arguments, near zero and shifted by ten billion. The same 24 functions make up both endpoint groups. Each set has 16 straight loops or generator sums and eight rectangular ones. These programs informed the design. Their results measure costs on a known shape.

The table gives the range of **mean times per program** over four passes on one Apple Silicon Mac, then the ratio of summed 0.43 time to summed trial time within each pass. Each program contributes the median of three observations per method. Ratios above one favour the trial. The [complete tables](TABLES.md) retain all 16 conditions, absolute times, win counts and worst losses.

| Boundary | Range | Size | Direct | 0.43 | Trial | 0.43 / trial |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Imported | Relative | 8 | 0.86–1.08 µs | 120.17–161.32 µs | 4.61–5.69 µs | 26.081–34.127× |
| Imported | Near | 8 | 0.61–0.64 µs | 14.07–102.66 µs | 3.42–3.68 µs | 4.111–27.946× |
| Imported | Distant | 8 | 1.30–1.58 µs | 246.55–264.97 µs | 5.97–6.26 µs | 41.319–42.337× |
| Imported | Relative | 200,000 | 14.64–16.97 ms | 254.65–306.68 µs | 256.28–300.76 µs | 0.965–1.020× |
| Imported | Near | 200,000 | 14.00–14.98 ms | 274.35–312.85 µs | 278.98–338.66 µs | 0.924–0.992× |
| Imported | Distant | 200,000 | 21.39–26.09 ms | 271.70–343.46 µs | 278.45–314.56 µs | 0.976–1.092× |
| Empty bytecode | Relative | 8 | 94.38–101.50 ms | 103.27–111.90 ms | 102.21–109.11 ms | 1.010–1.026× |
| Prepared bytecode | Relative | 8 | 42.23–43.74 ms | 45.62–46.57 ms | 44.41–45.78 ms | 0.996–1.037× |
| Empty bytecode | Relative | 200,000 | 112.53–118.87 ms | 112.07–116.56 ms | 112.56–118.21 ms | 0.976–0.997× |
| Prepared bytecode | Relative | 200,000 | 59.46–61.02 ms | 49.26–50.13 ms | 49.27–49.86 ms | 0.991–1.018× |

### Where the average hides a cost

At size eight the trial beat 0.43 on **96 of 96** distant comparisons, **61 of 96** relative comparisons and **28 of 96** near comparisons. Each count covers 24 jobs, two input seeds and two Python releases. Near zero, the old check often finishes quickly. A few expensive misses can dominate a total even if most programs become slower. The interpreter version matters too. To cover implicit small literals, the old check on Python 3.14 and later includes 0 through 255 even if those integers do not appear in the constant pool.

A gain from launch must include the cost of getting the interpreter ready. On eight relative visits, the ratio of 0.43 to the trial ranged from 0.996 to 1.037 across the two bytecode conditions. No launch comparison against 0.43 passed the 1.10 rule.

### A sharp boundary with very different costs

At size 384, all 16 lines go straight to Python. Each rectangle has 19 rows of 21 columns, so the reader still sees 399 visits. At size 385 every program goes through the reader. One extra visit switches all 16 lines to a more expensive plan. The [subgroup results](TABLES.md#what-happened-at-the-cutoff) show the size of the jump. A limit chosen to keep analysis off small calls is not a measured break-even point for every loop.

At size 200,000 the trial keeps every large shortcut. Comparisons against a direct loop include the arithmetic speedup in 0.43. Use the release column to isolate what the extra check buys. On a fresh process even the fast early return must pay for starting Python, reading inputs and importing the trial code.

## Would we put it on every call?

**No.** An unchanged preflight faced 192 programs outside the two design groups. The [follow-up plan](WIDER-PLAN.md) was published after initial results from the main experiment and before timing these functions. The check needed to beat 0.43 by a factor above 1.10 on every small pass and cost at most 10% extra on larger calls.

| Nominal size | Direct | 0.43 | Trial | 0.43 / trial |
| ---: | ---: | ---: | ---: | ---: |
| 8 | 0.76–0.82 µs | 60.53–66.59 µs | 59.52–64.98 µs | 1.008–1.029× |
| 4,096 | 376.11–442.75 µs | 273.94–280.32 µs | 276.18–282.27 µs | 0.991–0.993× |

The [eight groups](WIDER.md) kept every function. The check intercepted just one or two of the 45–48 calls that would have gone to the planner at size eight. At 4,096 it preserved 133 arithmetic shortcuts and added a small cost overall. These samples cover first calls in a running interpreter. All eight groups were already public and none was a blind test.

[Looking at the misses afterward](MISSES.md) identified 31 or 32 functions with one range call taking a single name as its argument. Together these jobs account for 64.98–65.91% of all 192 small-call microseconds in 0.43. That fraction includes the actual computation. It motivates checking simple counts separately. It cannot tell us how much time a different check would save.

## Verification

[The checks](check_spans.py) examine 2,304 argument sets on the design programs, including 288 large inputs. They read the range expressions independently from the source. For the endpoint programs, some reference implementations walk every position. An initial validation attempt stopped at one of these references and was restarted with a bounded calculation. No recorded timings used that giant input.

The fixed endpoint programs sum polynomials with degree at most three in each index. Their cumulative sums have degree at most four per axis. Holding the other arguments fixed, the verifier uses prefix lengths zero through four to evaluate the interpolation polynomial at the target lengths. It checks first that the replaced stop parameters occur only once. Each small prefix visits at most 16 cells. We compare these values with the separate reference at 2,000 and 200,000 before using the same identity at 10¹² + 17. The relative programs have their own constant-work references.

The same check revisits 4,732 earlier calls, including exceptions and argument changes, plus 418 giant witnesses. It exercises 862 signed and boundary examples, a keyword override and an exception with a visible effect. Across CPython 3.10–3.15 no early return intercepted an existing shortcut in the tested cases. The recognised subset of older calls varied by version. Future compilers may use other layouts.

## How the check works

The released planner already declines when **both** the number of visits and the length of the outer axis are at most 384. Bounding every integer in the call is cheap, but a coordinate or a weight of ten billion can defeat that test. The prototype tries to read only the range.

For a nonzero step `s`, the number of values in `range(a, b, s)` equals the number in `range(0, b - a, s)`. For `range(a, a + n, s)` the difference is `n`. For `range(a, a - n, s)` it is `-n`. Python handles signs and partial final steps directly. On a rectangle with `r` rows and `c` columns we check `max(r, r*c)`. A billion rows of zero columns still require a billion outer iterations.

The [experiment](early.py) reads the ordinary instruction bytes of a few local functions to learn how this interpreter loads the range arguments. It looks for those shapes in the supplied function, allowing a loop or a generator, a single line or a rectangle. Only plain integers within the existing size limit qualify. It handles the same origin in either order of an addition and rejects subtraction in the opposite order. A missing argument, a keyword, a zero step or an unrecognised layout goes to the existing engine. No instruction bytes are changed. There is no saved plan, background process or global hook.

The preflight can only elect to run the supplied function. It cannot select a formula. The ordinary reader retains that decision. This distinction protects the return value, but a wrong early choice could still make a very large job impractical. Treat the layout checks as experimental and version-specific. Use trusted ordinary source files. No claim covers arbitrary bytecode, other interpreters, patched built-ins or concurrent mutation.

## Reproduce the checks

Use the complete source tree at this study's revision. Start in the repository root with assertions enabled. The following commands check the original logs and regenerate the tables in memory. Running on both recording versions also checks the version-specific routing decisions in the wider comparison.

```sh
study=benchmarks/accelerator/ordinary-loops/small-spans
python3.13 -IBS -bb "$study/audit.py" verify
python3.15 -IBS -bb "$study/audit.py" verify
```

To take new measurements, supply new output directories. The recorders refuse to replace logs. The commands below use separate passes for each interpreter, with each group of timings run serially. Paths in the saved records are repository-relative.

```sh
out=$(mktemp -d)
for py in python3.13 python3.15; do
    for turn in 1 2; do
        "$py" -IBS -bb "$study/sample.py" --turn "$turn" --dest "$out"
        "$py" -IBS -bb "$study/wider.py" record --turn "$turn" --dest "$out"
    done
done
```

The archive holds three observations per method in the main study and nine in the follow-up. The [main recorder](sample.py) and [follow-up recorder](wider.py) reconstruct the orders from fixed seeds. Each log binds the input, answer, workload and library source to that run. The published replay checks these records, the method choices, the tables and the original [file list](frozen.sha256). New timings on another machine need their own analysis.
