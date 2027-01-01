# Speedups

Reusable algorithms for ordinary software, with differential tests and measured baselines. The examples run locally on generated data and earlier versions of this project's public source tree. The core package uses only the Python standard library.

[Speedups Galaxy · 796 notes and ten canvases](galaxy/README.md) · [First-run comparison](https://github.com/hugolikesC/speedups/releases/download/galaxy-v2.3.0/First-answer-mix.html) · [Latest release and wheel](https://github.com/hugolikesC/speedups/releases/latest) · [All 60 releases and verified files](downloads/README.md) · [Row demo](examples/rows/README.md) · [Query demo](examples/queries/README.md) · [Best results and tradeoffs](reports/best.md) · [Highlights](reports/highlights.md) · [Performance reports](reports/README.md) · [Experiment catalog](labs/README.md) · [Benchmarks](benchmarks/README.md) · [Independent tests](labs/CHALLENGES.md)

[Faster first commands on macOS](https://github.com/hugolikesC/speedups/releases/tag/directlaunch-v0.1.0) improved all 24 tested commands twice under three CPython versions. Including the parent process, the total improved by 1.21× to 1.27×. When Python 3.15 already had the standard launcher loaded, it improved by about 1.3%. [Build and use it](benchmarks/accelerator/direct-launch/README.md) · [All 1,920 timings and limits](benchmarks/accelerator/direct-launch/RESULTS.md).

[FirstStep 0.3.0](https://github.com/hugolikesC/speedups/releases/tag/firststep-v0.3.0) verifies multiple repeating regions in expanded bytes. Import and first answer improved over 0.2.0 twice on 88 of 96 Mac jobs and 89 on Debian. The inputs were eight held-out synthetic streams. [Install and try it](benchmarks/accelerator/guarded-steps/firststep/patchwork/USAGE.md) · [Results, losses and 15,840 observations](benchmarks/accelerator/guarded-steps/firststep/patchwork/RESULTS.md).

[FirstStep 0.2.0](https://github.com/hugolikesC/speedups/releases/tag/firststep-v0.2.0) adds longer cycle checks, sums with changing divisors and a single command. Compared with 0.1.0, the first import and answer improved twice on seven of twelve new Mac jobs and eight in Debian. Against the better ready Python implementation it won six and seven respectively. [Install and try it](benchmarks/accelerator/guarded-steps/firststep/segments/USAGE.md) · [All 11,280 observations](benchmarks/accelerator/guarded-steps/firststep/segments/RESULTS.md).

[FirstStep 0.1.0](https://github.com/hugolikesC/speedups/releases/tag/firststep-v0.1.0) loads one Python module for integer loops, byte scans and state updates. The first import and answer beat all twelve new literal loops at one million units. Against independent Python solutions it retained four repeated wins on the Mac and five in Debian. [Install and try it](benchmarks/accelerator/guarded-steps/firststep/USAGE.md) · [All 7,488 observations and the limits of those gains](benchmarks/accelerator/guarded-steps/firststep/RESULTS.md).

[Verified repetitions](benchmarks/accelerator/guarded-steps/firststep/motifs/RESULTS.md) let a first call skip over 99.97% of the rule updates on twelve programs sharing a repeated word. Including import, this experiment improved on 0.2.0 by 2.80× on the Mac and 5.04–6.96× in Debian. One changed byte stopped the proof.

[Five ways to skip work](benchmarks/accelerator/guarded-steps/firststep/skips/RESULTS.md) improved the first answer on eight of twelve development programs twice on the Mac. Only two of the next twelve retained the advantage over FirstStep 0.1.0. The [full comparison](benchmarks/accelerator/guarded-steps/firststep/skips/TABLES.md) includes setup, command launch and C controls.

[ByteStep](benchmarks/accelerator/guarded-steps/bytes/README.md) takes a byte loop and a separate input file. On a million bytes of public code, it beat the better Python command on twelve held-back programs twice on both tested systems. [Comparison with Python, the same compiler without shortcuts and dedicated C](benchmarks/accelerator/guarded-steps/bytes/RESULTS.md).

[LoopRun 0.1.0](https://github.com/hugolikesC/speedups/releases/tag/looprun-v0.1.0) reads a supported Python integer loop without starting Python. [Usage and builds](benchmarks/accelerator/guarded-steps/first-process/native/hybrid/binding/ordinary/command/README.md). For twelve new million-step files the better Python command took 6.37–7.28× as long on the Mac and 15.00–15.99× as long in the Debian VM. Prebuilt C had the lower total on both. [Full comparison](benchmarks/accelerator/guarded-steps/first-process/native/hybrid/binding/ordinary/command/RESULTS.md)

[Download StepFast 0.2.0](https://github.com/hugolikesC/speedups/releases/tag/stepfast-v0.2.0) for Apple Silicon or ARM64 Linux, including a CPython wheel and command-line tools. [Package guide](benchmarks/accelerator/guarded-steps/first-process/native/hybrid/distribution/USAGE.md) · [Setup measurements](benchmarks/accelerator/guarded-steps/first-process/native/hybrid/binding/RESULTS.md) · [Debian repeat of all three studies](benchmarks/accelerator/guarded-steps/first-process/native/hybrid/linux/RESULTS.md)

[Instant Loop](benchmarks/accelerator/guarded-steps/first-process/native/hybrid/binding/ordinary/README.md) reads a supported ordinary Python range loop. At a million iterations, twelve new loops together took 2.78–2.98× as long as the translator from launch, or 10.77–12.31× as long inside Python including imports. Five beat their stronger alternatives twice. [See every result and the eight-iteration losses](benchmarks/accelerator/guarded-steps/first-process/native/hybrid/binding/ordinary/RESULTS.md).

[StepFast](benchmarks/accelerator/guarded-steps/first-process/native/hybrid/RESULTS.md) can prove repeated updates and compile what remains. On ten new ten-million-step simulations, the better Python command took 15.1–16.0× as long and precompiled C took 1.17–1.22× as long in total. C won overall at one million steps. [Run a rule](benchmarks/accelerator/guarded-steps/first-process/native/hybrid/README.md) · [Check each job](benchmarks/accelerator/guarded-steps/first-process/native/hybrid/TABLES.md)

[StepRun](benchmarks/accelerator/guarded-steps/first-process/native/RESULTS.md) compiles a new integer rule in the process that answers it. Across eight previously unseen million-step jobs it was 4.10–4.92× as fast as the better Python control. Prebuilt C usually finished first. [See the 44-program comparison](benchmarks/accelerator/guarded-steps/first-process/native/TABLES.md).

[Speedfind 1.1.0](https://github.com/hugolikesC/speedups/releases/tag/speedfind-v1.1.0) checks a whole list of terms against local files. With 8.4 million matches, [peak memory fell from 269 MiB to 6.4 MiB](benchmarks/accelerator/first-search/SUMMARY.md). On 100 ordinary searches of project files the total time changed by less than 2% from 1.0. [Run the example](benchmarks/accelerator/first-search/command/stream/RELEASE.md).

[Speedindex for Markdown](benchmarks/accelerator/one-shot/README.md) · [Results from two sessions](benchmarks/accelerator/one-shot/SUMMARY.md) · [Scanner wheels](benchmarks/accelerator/native-headings/WHEELS.md)

[Sortfile for labeled records](docs/sortfile.md) · [Measured from launch to exit](benchmarks/accelerator/rank-launch/SUMMARY.md) · [Lighter Python repeat](benchmarks/accelerator/rank-launch/REPEAT.md)

[Speedups Batch](benchmarks/accelerator/fresh-process/README.md) answers filtered totals, overlapping byte searches, directed path questions and range statistics. The [12,960-launch comparison](benchmarks/accelerator/fresh-process/RESULTS.md) includes strong controls and losses.

[Count and sum tree joins](benchmarks/accelerator/tree-join/README.md) with Python, SQLite or Rust. See the [controlled high-fanout example](benchmarks/accelerator/tree-join/RESULTS.md) and the [in-memory comparison with 24 specialists](benchmarks/accelerator/tree-join/FUNCTIONS.md).

[Speedups Sum 1.0.0](https://github.com/hugolikesC/speedups/releases/tag/sum-v1.0.0) reads a table query and prints one exact integer. Over 72 reserved jobs the installed Python solver took [4.69× and 3.90× as long](benchmarks/accelerator/query-command/SUMMARY.md) from launch to exit. The two native solvers traded places.

[Speedups Curve 1.1.0](https://github.com/hugolikesC/speedups/releases/tag/curve-v1.1.0) sums integer formulas with rates that change at quadratic thresholds. From JSON in memory it ran [5.46× and 5.31× faster](benchmarks/accelerator/first-command/fast-curve/RESULTS.md) than 1.0 on 72 transfer cases. One launch took about as long. A batch of 32 was 26.26× and 30.67× faster than 32 individual launches of 1.0. [Try the examples](benchmarks/accelerator/first-command/fast-curve/RELEASE.md).

[Speedups Packet 1.3.0](https://github.com/hugolikesC/speedups/releases/tag/packet-v1.3.0) handles nine operations and up to 128 requests per launch. It can read an integer sum directly. On 24 large planning questions the original loops took [11.88× to 16.80× as long from launch](benchmarks/accelerator/formula-sums/native/command/SUMMARY.md). Tailored Go programs were competitive. [Try the examples](benchmarks/accelerator/formula-sums/native/command/RELEASE.md) or compare the [earlier 1.2 release](benchmarks/accelerator/first-command/expanded/RESULTS.md).

[Speedups First 1.0.0](https://github.com/hugolikesC/speedups/releases/tag/first-v1.0.0) combines table sums, integer ranges, repeating updates and weighted paths in one executable. It uses 69.3% less space than the four programs together. In [2,880 launches](benchmarks/accelerator/first-command/RESULTS.md), the installed Python accelerator took 4.29× and 3.85× as long in total on 72 reserved jobs. The original Go tools were slightly faster overall. See [examples and limits](benchmarks/accelerator/first-command/RELEASE.md) and [application-specific controls](benchmarks/accelerator/first-command/EXPERTS.md).

Separate downloads are available for [Step](https://github.com/hugolikesC/speedups/releases/tag/step-v1.0.0) and [Ranges](https://github.com/hugolikesC/speedups/releases/tag/ranges-v1.0.0). The [route comparison](benchmarks/accelerator/walk-command/RESULTS.md) includes the first read of each input.

## One accelerator

[Choose a first-run tool](docs/first-run.md) · [Quick start](docs/command-line.md) · [Operations](docs/accelerator.md) · [Stream planner](docs/streams.md) · [Measured gains and losses](benchmarks/accelerator/INDEX.md) · [Download the offline explorer](https://github.com/hugolikesC/speedups/releases/download/v0.23.0/speedups-results.html)

Install the wheel in a virtual environment with Python 3.10 or later. It has no required dependencies. The commands use local data.

~~~sh
python3 -m pip install https://github.com/hugolikesC/speedups/releases/download/v0.44.0/speedups_lab-0.44.0-py3-none-any.whl
python3 -m speedups first
python3 -m speedups demo
python3 -m speedups plan
python3 -m speedups compare
~~~

### Sum costs that round to whole units

```python
from speedups.accelerator import Accelerator

engine = Accelerator()
rule = "sum(((items+x+box-1)//box)*(price+rise*x) for x in range(n))"
assert engine.rounded_query(rule, dict(n=5, items=9, box=5, price=10, rise=2)) == 188
```

[Price orders, whole packs and other rounded quantities](docs/rounded.md) without visiting each position. On 24 applications at 200,000 positions the Python loops took [240× and 296× as long](benchmarks/accelerator/rounded/interface/RESULTS.md) as the checked formula in a running interpreter. In fresh processes without saved bytecode the ratios were 1.13× and 1.17×. The simple loop won every eight-position comparison against the 0.30.0 formula reader.

In 0.30.0 the same API can [skip the general parser](benchmarks/accelerator/rounded/interface/readers/launch/RESULTS.md). Across 48 formulas, a fresh process with an empty bytecode directory took 1.76× and 1.14× as long with the previous version. Extra parentheses around the entire sum can still invoke the original reader.

### Keep a Python loop and try a shortcut

Save the function in a trusted `.py` file. The [loop wrapper](docs/loops.md) checks the code and the arguments. If it cannot translate the calculation, it runs the original.

~~~python
from speedups.loops import accelerate


@accelerate
def count_departures(minutes, interval):
    count = 0
    for t in range(minutes):
        if t // interval > (t - 1) // interval:
            count += 1
    return count


assert count_departures(720, 15) == 48
~~~

Version 0.44 can [skip source analysis on some short loops](docs/loops.md#a-short-loop-with-a-large-price) over `range(n)`. At size eight, the 0.43 wrapper took 1.40–1.49× as long as the new one on a first answer with imports ready, across [384 cases](benchmarks/accelerator/ordinary-loops/single-count/RESULTS.md). Direct Python remained fastest on tiny jobs. On the larger mix the extra check cost 0.18–0.45% on average across the four passes.

Version 0.43 recognises [ranges described by a start and a length](docs/loops.md#a-starting-position-and-a-length). In [24 targeted programs](benchmarks/accelerator/ordinary-loops/range-lengths/RESULTS.md) of size 200,000, plain Python took 49.52× to 54.72× as long with imports ready and 1.19× to 1.24× as long from launch with prepared bytecode. With empty bytecode the two were within 3%. The wrapper regressed at size eight. Use the ordinary call there.

Version 0.42 reuses the expression it has already read for [sums with large coordinates](benchmarks/accelerator/ordinary-loops/plain-sums/RESULTS.md). On 24 distant inputs the earlier version took 1.28× to 1.34× as long with imports ready. With a fresh process and empty bytecode the average saving was 6–13 ms. The wrapper found [no shortcut in 24 more varied programs](benchmarks/accelerator/ordinary-loops/plain-sums/transfer/RESULTS.md).

Version 0.41 can sum [polynomial charges far from zero](docs/loops.md#large-coordinates-and-higher-powers). At size 200,000 on [24 targeted programs](benchmarks/accelerator/ordinary-loops/power-sums/RESULTS.md), ordinary Python took 37.76× to 62.62× as long after imports. From launch it took 1.34× to 1.40× as long with prepared bytecode and 0.99× to 1.08× with an empty bytecode directory. Hand-written formulas were faster overall.

Version 0.40 can skip a source read when the arguments rule out a useful shortcut. Across [168 small calls](benchmarks/accelerator/ordinary-loops/small-calls/RESULTS.md), creating an engine and using `run_loop` took 71 to 79 microseconds per job on average after imports, down from 198 to 220 in 0.39. Direct calls averaged less than one microsecond. Neither test of a fresh process showed a consistent 10% gain.

Version 0.39 recognises [six more calculations](docs/loops.md#combined-calculations), including two shifted repeating schedules. Across [24 new programs](benchmarks/accelerator/ordinary-loops/combinations/RESULTS.md) at size 100,000, the original functions together took 1.49× to 1.52× as long as creating and using a wrapper with imports ready. Eight took shortcuts. At size 64, ordinary Python was much cheaper.

Version 0.38 can [parse a single function in a larger module](benchmarks/accelerator/ordinary-loops/modules/RESULTS.md). With 192 KiB of surrounding definitions, creating a wrapper and calling it once took 21.79× to 28.97× as long in 0.37. That comparison starts after imports. The study reports fresh launches separately. A single-function file showed no consistent improvement.

Version 0.37 recognises timetable intersections, digit charges, weighted routes and conditional prices. At one million positions the original functions took [2.32× to 4.16× as long from launch](benchmarks/accelerator/ordinary-loops/routes/RESULTS.md) on two sets chosen for these calculations. Of 48 examples, 47 used a shortcut. On [24 new everyday programs](benchmarks/accelerator/ordinary-loops/field/RESULTS.md) none did. Try the [four examples](docs/loops.md#timetables-digit-charges-journeys-and-changing-prices) before using the wrapper on your own code.

Version 0.36 adds generator sums, one or two changing counters and periodic conditions such as `minute % 15 == 0`. Across 48 targeted large examples the original functions took [1.37× to 2.76× as long from launch](benchmarks/accelerator/ordinary-loops/expressions/RESULTS.md). Among 24 more varied functions, only three or four used a shortcut. For tiny workloads keep the plain function.

On 24 large examples written for this kind of arithmetic, the ordinary functions took [2.00× to 3.15× as long from launch](benchmarks/accelerator/ordinary-loops/analysis/RESULTS.md). For tiny inputs the plain loop won. Check `loop_method` before trying a very large input.

### Write a sum and let the library choose

```python
from speedups.formula import sum_formula

kits = "sum(x*y for x in range(n) for y in range(h) if x+y <= limit)"
assert sum_formula(kits, dict(n=8, h=8, limit=7)) == 126
```

The [formula reader](docs/formula.md) can choose a changing charge, a rounded quantity, a comparison between two schedules or a grid. On 24 examples with a million terms or 1,600 × 1,200 grids, ordinary loops took [2.59× to 4.79× as long from launch](benchmarks/accelerator/formula-sums/interface/RESULTS.md). Tiny loops usually finished sooner.

### Total a grid without scanning every point

```python
from speedups.grid import grid_sum

unit = (1,) + (0,)*9
assert grid_sum(8, 8, ((1, 1, 7),), unit) == 36
```

Count all pairs of nonnegative item quantities with at most seven items in total. [Grid totals](docs/grid.md) also handle weights and multiple limits. On 24 grids of 100,000 × 120,000, computing one column at a time took [2.83× to 4.85× as long from process launch](benchmarks/accelerator/grid-totals/interface/RESULTS.md). At 640 × 480 the column method often finished sooner from launch.

### Compare two rounded schedules

```python
from speedups.paired import paired_sum

unit = (1,) + (0,)*9
assert paired_sum(10**15, (1, 0, 2), ">", (1, -1, 2), unit) == 5*10**14
```

The first count is ahead on every even tick. [Compare the two counts](docs/paired.md) and choose a charge without visiting all the switches. At a million positions, ordinary loops took [2.93× to 4.87× as long](benchmarks/accelerator/lattice-sums/interface/RESULTS.md) from process launch on 24 synthetic applications. Short loops can still win.

### Charge by date and volume together

```python
from speedups.tiered import tiered_sum

rate = ("if", "x", "<", 0, 1, -2, 10, 12)
fee = ("if", "y", ">=", 0, 1, -3, 5, 0)
bill = ("+", ("*", rate, "y"), fee)
assert tiered_sum(5, 1, 13, 5, bill) == 163
```

A change in either the order number or the box count can change the [rate](docs/tiered.md). On 24 applications at one million positions, ordinary loops took [2.37× to 3.78× as long](benchmarks/accelerator/blended/interface/RESULTS.md) when starting a new Python process. Short loops and specialized formulas can be quicker.

### Count time at each load

```python
from speedups.accelerator import Accelerator

engine = Accelerator()
print(engine.load_histogram(8, ((1, 5, 3), (4, 7, -4))))
# ((-4, 2), (-1, 1), (0, 2), (3, 3))
```

[Conditional sums and event loads](docs/conditional.md) can skip long spans between changes. Their direct controls often win on tiny inputs. [Tests that include reading a formula](benchmarks/accelerator/conditional-sums/RESULTS.md) also show when application-specific arithmetic wins.

### Sum every possible window

Use [weighted walks](docs/walk.md) for repeating routes with one successor and a signed cost per state. A batch can share paths even when every starting point differs.

```python
from speedups.accelerator import Accelerator

engine = Accelerator()
assert engine.walk((1, 2, 1), (7, -2, 5), ((0, 7), (2, 10**15))) == (
    (1, 16), (2, 1500000000000000)
)
```

Use [nested range sums](docs/range-sums.md) for a single polynomial total over integer ranges. The next expression counts all contiguous windows of a trillion blocks. It uses no saved plan.

```python
from speedups.accelerator import Accelerator

windows = "sum(1 for end in range(n) for start in range(end+1))"
assert Accelerator().range_sum(windows, {"n": 10**12}) == 500000000000500000000000
```

### Skip repeated steps and keep the exact final counters

Use [repeated updates](docs/periodic.md) when each step updates all counters together and a short schedule repeats. The following calculation tracks stock and cumulative end-of-shift stock. The first shift adds three units, the second removes one.

```python
from speedups.accelerator import Accelerator

shifts = (((1, 0, 3), (1, 1, 3)), ((1, 0, -1), (1, 1, -1)))
assert Accelerator().advance((10, 0), shifts, 3) == (15, 40)
```

Across 24 reserved 200,000-step examples, the [research implementation](benchmarks/accelerator/periodic/RESULTS.md) was 827× and 812× as fast in total as the direct loops. It lost every comparison with the 12-step loops. The tests began with inputs in memory. The public method also checks shapes and limits integer growth.

### Count and price combinations in one call

The [query interface](docs/sums.md) can sum a limited Python comprehension over integer tables. It builds its own indexes during the call and keeps none of them afterward. In [5,160 whole commands](benchmarks/accelerator/sum-query/RESULTS.md), larger reserved jobs gained about 2× in total and smaller ones usually lost time.

```python
from speedups.accelerator import Accelerator

items = {"orders": ((2, 7, 0, 6), (3, 8, 0, 9)), "offers": ((1, 6, 100, 0), (2, 10, 150, 0))}
formula = "sum(o[0]*q[2] for o in orders for q in offers if q[1]>=o[3])"
assert Accelerator().sum_query(formula, items) == 950
```

### Use column numbers and computed tie-breakers together

[Rank a tuple by columns](docs/columns.md) with `Accelerator().rank_columns(rows, 0, 1, limit=16)`. In a matching Apple Silicon wheel, `Accelerator.from_bundled()` selects the compiled method from the input and request sizes. [The packaged method](benchmarks/accelerator/rank-route/RESULTS.md) took about 27% less time in total than the best fixed control on 99 new synthetic applications. It lost most individual comparisons with that control. When request sizes are consistent, check [the workload mix](benchmarks/accelerator/rank-route/MIX.md) before choosing.

### Skip work when the first key settles the order

To take a stable prefix of an ordered batch, [rank_once](docs/order.md) can skip the second key on singletons and later groups. The optional native method is `rank_bundled`. It beat the fastest fixed Python control by 1.41× and 1.38× in total on 72 held-back inputs of 4,096 rows. Inputs and modules were already in memory. Some individual jobs took longer.

~~~python
from speedups.order import rank_once

jobs = ((2, "Moss"), (1, "Elm"), (2, "Fern"), (3, "Oak"))
first = rank_once(jobs, lambda r: r[0], lambda r: r[1].casefold(), limit=2)
assert first == ((1, "Elm"), (2, "Fern"))
~~~

### Get the first result without tuning

Use [`map_once`](docs/first.md) to process one tuple with a pure function and immutable answers. It can skip equal work inside the first call. When distinct records share an intermediate value, [`map_stages`](docs/first.md#two-transformations-in-one-call) can skip the second step for repeated values. For a sequence of changes use [`first_integers`](docs/first-integers.md) or [`jobs.first(job)`](docs/streams.md) to avoid generating examples and timing multiple strategies. [Prebuilt Apple Silicon wheels](docs/first-install.md) add `map_bundled`, `map_stages_bundled` and `Accelerator.from_bundled()` for CPython 3.10–3.15. Choose that installation if you want native execution without running a local compiler.

~~~python
from speedups.first import map_once

def normalize(label):
    return " ".join(label.casefold().split())

labels = ("Blue  XL", "Red", "BLUE xl") * 4096
assert map_once(normalize, labels) == ("blue xl", "red", "blue xl") * 4096
~~~

On one arm64 Mac, [65,536 repeated labels](benchmarks/accelerator/startup/RESULTS.md) took 60.05 and 57.59 ms from interpreter launch with the portable method, compared with 87.21 and 81.57 ms directly on Python 3.13 and 3.15. In [4,752 batches on 99 more tasks](benchmarks/accelerator/first-maps/RESULTS.md) the same algorithm cut total time by about 27% after import. It lost most individual comparisons, including many short jobs, and a dictionary of distinct keys was faster in total. Keep your current implementation as a control.

### Handle changes and recurring reports

A shop ranks order positions by how many boxes are in stock. A change to product 0 moves both orders for that product up the ranking. Ties favor the earlier position. The same calculation can handle live changes or select a way to run complete reports.

~~~python
from speedups.accelerator import Accelerator

stock = {"0": 18, "1": 27, "2": 12}
program = (Accelerator().watch(lambda item, read: read(str(item)), stock)
           .then(lambda units: units // 3)
           .top(2)
           .emit(("first", "second"), style="object"))
assert program((0, 1, 0)) == b'{"first":1,"second":0}'
assert program((0, 1, 0), {"0": 30}) == b'{"first":0,"second":2}'

program.reset()
jobs = program.streams(integers=True, size=3)
training = ((((0, 1, 0), None),), (((2, 1, 1), {"2": 45}),) * 6)
chosen = jobs.tune(training)
new_report = (((2, 0, 1), None), ((2, 0, 1), {"2": 36}))
assert jobs.first(new_report) == jobs.reference(new_report)
assert chosen(new_report) == jobs.reference(new_report)
assert chosen(new_report)[-1] == b'{"first":0,"second":2}'
~~~

The planner checks complete answers on training examples before selecting a method. Here `integers=True` promises plain integers in both stages. With `size=3`, every ID from 0 through 2 must be valid at every step. Omit any promise that does not hold. For an existing application, pass `baseline=your_function` to `streams` to include your own pure implementation as the reference. [Save the choice](docs/streams.md) for independent jobs with the same starting state and rules.

The [paired trial](benchmarks/accelerator/baseline/README.md) compared a tuned plan with calling that same function directly. Direct calls won every first cycle including setup. After setup the plan saved 7.82–8.61% of total time on 20 portable jobs and 13.40–17.60% on a 12-job subset with native integer code enabled. Most individual portable jobs still lost. These were synthetic tests on one Mac. Check [setup costs and projected payback](benchmarks/accelerator/baseline/POOLED.md) before tuning.

The same engine supports [integer pipelines and JSON](docs/integer-output.md), [byte translation and tables](docs/tables.md), [ordered edits](docs/accelerated-edits.md), [document summaries](docs/accelerated-documents.md) and [state machines](docs/scan.md). For other complete functions, the [selection API](docs/tuning.md) lets you supply and compare your own alternatives.

## Try the package

Use Python 3.10 or later. Run these examples from the source checkout. The core uses the standard library. An optional native build needs a trusted C11 compiler and development headers for regular GIL-enabled CPython. The package does not download binaries or compile anything on import.

```sh
python3 -B -m examples.accelerator
python3 -B -m examples.queries.try_queries
python3 -B -m examples.rows.try_rows
```

The examples are in the source checkout. For an installed wheel see [nested queries](docs/nested.md), [building and loading the C engine](docs/fastqueries.md), [ordinary flat dictionaries](docs/fastobjects.md), [fixed output fields](docs/fastrows.md) and [reusing prebuilt files](docs/prebuilt.md). The [short reports](reports/README.md) give measurements, input contracts and counterexamples.

## Can one method speed up everything?

[The short answer](reports/universal.md) explains why no method can beat every correct program on every input. The [broader trial](benchmarks/universal/README.md) tests how often one automatic policy helps on unfamiliar workloads.

One [shared interval engine](benchmarks/intervals/RESULTS.md) beat direct recomputation on 56 of 66 streams on both tested interpreters. The three methods chosen for their individual tasks beat the shared engine on every stream. The [cross-application collection](benchmarks/general/README.md) follows 99 proposals, including adverse inputs and independently written comparisons.

## Recent experiments

[How many workers should run at once?](benchmarks/accelerator/work-queues/README.md) Across 734 short editorial assignments, 24 workers led single batches and 20 led refilled queues in aggregate. Service delays were large enough to change some winners between passes. The [individual runs](benchmarks/accelerator/work-queues/RESULTS.md) include those delays.

[Speedups Prefix](benchmarks/accelerator/rank-prefix/README.md) ranks records in memory. It beat the fastest fixed alternative in total by 1.1385× and 1.1706× on 24 new synthetic applications. It lost every comparison on a reverse-ordered rail archive. The [optional native wheels](https://github.com/hugolikesC/speedups/releases/tag/prefix-v1.0.0) leave the existing package unchanged.

- When edits are provided, [a state table can automate local reprocessing](benchmarks/automata/SUMMARY.md). On 22 synthetic streams the geometric mean speedup was 11.01× to 12.17× over a direct C scan, and 1.13× to 1.18× over a previous incremental editor. Specialists won most comparisons.
- When only entire files arrive, [a snapshot experiment](benchmarks/revisions/SUMMARY.md) found that searching for shifted blocks helped expensive scans and hurt cheap scans over unrelated data. The [package implementation](docs/revisions.md) adds a direct path for low reuse.
- For [live rankings](benchmarks/sets/SUMMARY.md), keeping a sorted reserve beat heap selection by a geometric mean of 11.98× to 13.11× in the original prevalidated experiment. The [package interface](docs/ranking.md) checks each update and uses a different policy.

- When edit offsets are available, [updating a whole-document summary](benchmarks/splices/SUMMARY.md) beat a full scan in 21 of 22 new streams on each Python version. The geometric mean speed ratio was 7.33× against rescanning and 1.58× to 1.75× against a simple block cache. Application specialists were faster.

- On 2,904 flat dictionaries, the [experimental UTF-8 writer](benchmarks/objects/next/SUMMARY.md) took less time than orjson in 18 fresh processes. The median speed ratio was 1.466× for encoding and 1.113× with a shared decoding step. The test covers a restricted scalar schema.
- On [wide queries](benchmarks/requests/native/wide/SUMMARY.md), sparse storage reduced memory when few questions were reached. Its small speed advantage in development disappeared on the next six streams. [Process memory](benchmarks/requests/native/wide/resident/RESULTS.md) and [allocation tracing](benchmarks/requests/native/wide/memory/RESULTS.md) show different parts of the cost.

## Speed up short programs

The package [loads each tool on first use](docs/imports.md). A fresh Python process exporting four dashboards took about 45 ms with this change, down from about 90 ms with eager imports on CPython 3.13 and 3.15. The [six-way comparison](benchmarks/pipeline/accelerated/startup/PACKAGE.md) includes reading the prepared input and writing 233,585 bytes. The faster direct script still beat the checked Python path on a single pass in both versions. [Additional tests](benchmarks/imports/RESULTS.md) compare eight tasks, including a program that loads every export.

For applications using native queries or fixed-row output, [build once and reuse the same file](docs/prebuilt.md). The [fresh-process basket trial](benchmarks/requests/native/startup/load/RESULTS.md) separates the effect of file reuse from reducing the loader's Python imports. A complete 4,096-update run took 50.856 ms with the lightweight loader versus 96.180 ms for checked Python on 3.13. A two-update run still favored a plain recalculation.

## Choose by workload

| Workload | Start here | When to skip it |
|---|---|---|
| Ordered top k after batches of score changes | [TopK](docs/ranking.md) | A one-off sort or a small number of known priority bands |
| Repeated complete files with no edit positions | [SnapshotReducer](docs/revisions.md) | Cheap scans, unrelated snapshots or summaries that cannot be combined in order |
| Flat dictionaries as UTF-8 JSON, including changing keys | [Optional native object writer](docs/fastobjects.md) | Nested objects, floats, or a general encoder already meets your needs |
| The same JSON fields with new scalar values | [FixedRows](docs/fixed.md) or the [optional C writer](docs/fastrows.md) | Labels change, payloads are nested or you only need one reply |
| Conditional calculations with changing requests | [NestedQueries](docs/nested.md) or the [checked C engine](docs/fastqueries.md) | Inputs have hidden side effects or work changes almost every time |
| Fixed calculations after input changes | [Graph and EditGraph](docs/graph.md) | Dependencies cannot be declared or nearly every input changes |
| Complete JSON replies from versioned records | [SnapshotEncoder](docs/snapshots.md) | A version can change its meaning, or you lack stable IDs |
| A batch of pure function calls with unknown repetition | [AdaptiveMap](docs/adaptive.md) | Calls have side effects or equal keys can give different answers |
| Many repeated IDs within complete lists | [map_batches](docs/batched.md) | You cannot temporarily hold every distinct answer in a list |
| Recurring requests over a finite set of fields | [map_edits](docs/validated.md) | The set of IDs grows without bound or callback inputs are hidden |
| Repeated requests after sparse edits | [TrackedMap](docs/tracked.md) | Edits can go unreported, callbacks are cheap or most requests change |
| Unknown number of future queries on the same data | [AdaptiveQuery](benchmarks/queries/README.md) | You already know which method is cheaper |
| A single task with several resumable methods | [race](benchmarks/race/README.md) | A step could block or the answers might differ |
| Search a range from both ends without duplicating work | [Shared search](labs/shared_search/README.md) | You need the very first occurrence or already know which end wins |
| Search blocks in several plausible orders | [Weighted search](benchmarks/weighted-search/README.md) | You need a guarantee about elapsed time or costs are unknown |
| Time per step differs between methods | [timed_race](benchmarks/independent-races/README.md) | A single step can take arbitrarily long |
| Different methods win for different request sizes | [Portfolio](labs/portfolio/README.md) | The same method usually wins |
| Independent calls that might benefit from threads | [ThreadMap](labs/threadmap/README.md) | A function is unsafe to run concurrently |
| Concurrent calls requesting the same data | [SingleFlight](docs/flight.md) | Keys almost never repeat |
| Many percentile or count queries on a static series | [RangeIndex](docs/ranges.md) | Very short slices or one query |
| Bookings, job queues and resource utilization | [IntervalIndex](docs/intervals.md) | You only need a single report |
| A pure per-file check over several Git revisions | [History](labs/history/README.md) | The result depends on neighbors or on the file path |
| One commit at a time, keeping a worker open | [Stream Git file checks](labs/history/live/README.md) | You need to release memory after every request |
| Count two byte values in large files | [BytePair](docs/bytepair.md) | Short buffers, a single small job or no trusted native build |
| Count bytes, lines and tabs in large committed files | [Small working buffer](labs/history/live/next/README.md) | The analysis needs a full file or uncommitted changes |
| A new process for each incoming commit | [Resume from one saved snapshot](labs/history/restart/README.md) | Cache handoff costs more than the avoided work |
| Repeated validation of independently editable events | [Calendar](labs/validation/HYBRID.md) | A change can invalidate other events |
| File changes, filters, arithmetic and scheduling | [Standalone experiments](labs/README.md) | Check each lab’s setup and baseline |

## Export ordinary flat dictionaries

[Fast objects](docs/fastobjects.md) preserves insertion order and checks scalar values. On 3,560 previously unseen dictionaries, 5.13 MB of UTF-8 output took **3.063 ms** versus 32.609 ms using a configured standard JSON encoder and 3.248 ms with orjson. In a [16-process comparison](benchmarks/objects/repeat/RESULTS.md), the advantage over orjson was about 4% on freshly decoded objects, disappeared on warm objects and shrank to 0.5% with decoding included. These comparisons cover CPython 3.13 on one machine. The [original results](benchmarks/objects/RESULTS.md) include the competing approaches and all losses.

## Reuse fixed fields without version IDs

~~~python
from speedups import FixedRows

send = FixedRows(("waiting", "bay")).encode
assert send((4, "west")) == b'[["bay","west"],["waiting",4]]\n'
assert send((3, "west")) == b'[["bay","west"],["waiting",3]]\n'
~~~

Keep the calculations you already have. [FixedRows](docs/fixed.md) caches labels and the last value fragments. The [matched application comparison](benchmarks/pipeline/RESULTS.md) holds either calculator fixed and changes the writer. Its research implementation assumes validated scalars. The package checks types and ranges by default.

The [optional checked C writer](docs/fastrows.md) in 0.16 reduced total time from **15.132 to 5.449 ms** versus 0.15 on CPython 3.13 for 5,726 replies. On 3.15 the change was 15.799 to 5.658 ms. It won all [44 new streams](benchmarks/pipeline/accelerated/next/RESULTS.md) against the previous version and 30 against the fastest direct method per stream. The extension was loaded before timing. The [library controls](benchmarks/pipeline/accelerated/libraries/RESULTS.md) include converting tuples to sorted pairs. For one-off programs account for [startup](benchmarks/pipeline/accelerated/startup/PACKAGE.md). You can [check a wheel offline](docs/wheel.md).

## Reuse calculations when a dependency changes

The [Python API](docs/nested.md) lets your calculation ask other questions, then records its dependencies as it runs. The [optional C engine](docs/fastqueries.md) also checks types, indices, callback results and nesting depth. It cut the sum of medians from **363.379 to 62.727 ms** on CPython 3.13 and from **309.774 to 54.951 ms** on 3.15 versus checked Python on 22 known streams. The [simpler C control](benchmarks/requests/native/RESULTS.md) won two of those streams. Custom application code won all 22. Review [memory costs](benchmarks/requests/native/memory/RESULTS.md) for a large question range.

If you can declare a fixed calculation and supply input edits, [Graph](docs/graph.md) also reuses intermediate results. [Six held-back application families](benchmarks/graph-edits/RESULTS.md) show both the gains on sparse changes and the cost on dense ones.

## Encode a complete snapshot

~~~python
from speedups import SnapshotEncoder

output = SnapshotEncoder()
assert output.encode({"b": 7, "a": 7}, {7: 15}) == b'[["a",15],["b",15]]\n'
assert output.encode({"b": 8, "a": 7}, {7: 15, 8: 25}) == b'[["a",15],["b",25]]\n'
~~~

[SnapshotEncoder](docs/snapshots.md) reuses escaped names and serialized payloads. Every ID must identify the same content throughout the stream. Issue a fresh ID on any change. See the [original selection](benchmarks/record-output/CHOICE.md) for the research version and its distinct implementation choices.

## Read large files in small pieces

On a [one-GiB history](reports/live-next.md), switching from batches of whole blobs to a 64 KiB working buffer cut the worker’s peak resident memory from **149.53 to 20.73 MiB**. Each commit still returned its complete JSON inventory. The median run fell from 2.33 to 2.19 seconds. A [separate comparison](labs/history/live/next/RESULTS.md) also shows the first case where a simpler reader beat the persistent tree plan in every round. See the [commands and scope](labs/history/live/next/README.md) before choosing a worker.

In a [follow-up on the same 1 GiB workload](reports/bytes.md), native newline and tab counting reduced median session time from **2.198 to 0.878 seconds** on CPython 3.13, with the same object verification. The smaller project history took 239 ms with that native build and 226 ms with direct counts. [See all ten recordings](labs/history/live/next/scan/RESULTS.md), including startup costs, two simpler C controls and six additional byte pairs.

## Decide when to reuse work

~~~python
import json
from speedups import AdaptiveMap

total = AdaptiveMap(lambda text: sum(json.loads(text)))
answers = total(["[2, 3]", "[3, 4]", "[2, 3]"])
assert answers == [5, 7, 5]
assert total.last.evaluations == 2
~~~

Version 0.6 measures a pilot of up to 64 items and checks up to 512 additional keys before deciding whether future work should be shared. For long inputs use the bounded [streaming interface](docs/adaptive.md).

**Does it transfer?** On 11 [previously unseen workloads](benchmarks/holdout2/REPORT.md), the revised selector beat plain mapping six times in each of two runs. It beat the fastest fixed alternative once in the first run and zero times in the second. On two 1,024-item HTML batches the selector avoided the same 749 calls. When the expensive strings repeated, it finished in 0.37 ms versus 9.19 ms directly. When the expensive strings were unique, it took 3.20 ms versus 3.15 ms directly. Which work disappears matters more than a count of repetitions.

A [wider comparison](benchmarks/universal/README.md) chose an experimental method on 18 batches before testing nine more. It beat direct execution on eight of the nine and the fastest fixed method per case on two. On four operations over this repository's source it helped two and slowed two. The [experimental code](benchmarks/universal/E/README.md) is separate from the packaged selector. See the [earlier results](reports/adaptive.md) for context.

[Stress tests of E and F](benchmarks/map-stress/SUMMARY.md) exposed severe slowdowns with colliding dictionary keys. On one constructed batch, E took 279 times as long as direct evaluation. Test key costs before using either method.

A [second test with seven fixed methods](benchmarks/confirmation/SUMMARY.md) locked a choice before opening sixteen more batches. Across two seeds on CPython 3.15, the selected method K took 18.30 ms in total. The better direct loop per batch took 30.01 ms and the best single fixed method took 27.49 ms. Picking the best fixed method separately per batch with hindsight took 17.43 ms. [Three Python versions](benchmarks/confirmation/RESULTS.md) show the same tradeoff. [A later audit](benchmarks/confirmation/verification/README.md) found wrong answers with custom list equality and large slowdowns on expensive keys. Use the linked adapter for list subclasses.

## Reuse within complete request lists

[map_batches](docs/batched.md) keeps at most K reusable answers between lists and temporarily holds each distinct answer a list needs. In a [17-ID cycle](benchmarks/batched-cache/cycle/SUMMARY.md) of JSON computations, grouping 64 requests at a time reduced 16.42 ms to 0.76 ms. A seventeenth permanent cache slot took only 0.20 ms. The [broader application test](benchmarks/batched-cache/SUMMARY.md) favored Python's built-in LRU. Use it as the first baseline.

An optional [compiled implementation](benchmarks/batched-cache/native/SUMMARY.md) beat the built-in cache in 143 of 144 comparisons on [24 new tasks](benchmarks/batched-cache/native/confirmation/SUMMARY.md) at 16 permanent entries. Across both seeds on Python 3.15, the sum of medians fell from 34.58 ms to 27.35 ms. An ordinary cache allowed to keep as many answers permanently as the compiled method holds temporarily won at 25.36 ms. Check [allocation peaks and retained memory](benchmarks/batched-cache/native/confirmation/MEMORY.md) before [trying it locally](benchmarks/batched-cache/native/install/README.md).

## Reuse answers after edits

When the set of fields and request IDs is small enough to retain, [map_edits](docs/validated.md) checks just the inputs a request used last time. On a [source-history pair](benchmarks/changes/validated/README.md) the package took 6.60 ms versus 24.63 ms for direct execution and 6.71 ms for a simple validation loop.

~~~python
from speedups.validated import map_edits

def line_total(item, read):
    return read(item) * read("count")

initial = {"tea": 3, "count": 2}
frames = [({}, ["tea"]), ({"count": 5}, ["tea", "tea"])]
assert list(map_edits(line_total, initial, frames)) == [[6], [15, 15]]
~~~

For bounded storage, use the reverse dependency index.

~~~python
from speedups import TrackedMap

def amount(item, read):
    return read(item) * read("units")

totals = TrackedMap(amount, {"units": 3, "tea": 5, "coffee": 7})
assert totals(["tea", "coffee"]) == [15, 21]
assert totals.update({"tea": 4}) == 1
assert totals(["tea", "coffee"]) == [12, 21]
assert totals.stats.hits == 1
~~~

[TrackedMap](docs/tracked.md) records the fields a request reads, including absent ones. Report every edit and use a deterministic function with shareable answers. The [package measurements](benchmarks/changes/package/RESULTS.md) on Python 3.15 include an import lookup that went from 9.54 ms to 2.34 ms. Checking previous reads on demand took 2.06 ms. Across twelve mixed workloads the mapper was slower overall. Prefer direct evaluation for cheap work or high churn.

In the [fresh comparison of twelve methods](benchmarks/changes/retest/SUMMARY.md), a fixed check of the last inputs had the lowest total on all three interpreters. It beat direct evaluation on half of the Python 3.15 observations. The method selected in advance failed a [dashboard regression](benchmarks/changes/retest/P/README.md).

## Reorder checks on new data

If three independent checks must all pass, reject rows cheaply before doing expensive work. On 63,626 lines of Python, [automatic filter ordering](benchmarks/filter-order/SUMMARY.md) cut a search for long annotated function signatures from 20.02 ms to 5.29 ms. A fixed order that checked the length first took 4.83 ms. On six new synthetic batches, the automatic method beat the original order three times and the fastest fixed order per batch zero times in each of two runs. Its [total on the six](benchmarks/filter-order/RESULTS.md) was about 19% lower than sticking with the original order.

## Skip unchanged source files

A [scan of 16 Git revisions](labs/history/SUMMARY.md) produced 6,454 Python file outlines. Reading everything and parsing each occurrence took 7.60 s. Caching by Git blob ID took 0.759 s. Reusing content and asking Git for changed paths in one batch took 0.548 s, including Git startup, lookups and complete result maps. Most files were unchanged. Once [both methods batched Git operations and reused results](labs/history/strong/README.md), skipping unchanged paths gave 1.095× on that history and 1.022× on an earlier history. In generated snapshots where every file changed, direct execution won the cheap line-count test.

If commits arrive one at a time, the [command-line tool](labs/history/restart/README.md) remembers just the last revision. On [16 later revisions](reports/restarts.md), running a fresh Python process each time took 13.585 s for full outlines and 2.687 s with reuse, including the first fill, all cache reads and writes, and JSON output. With all revisions available together the same answers took 0.959 s. The [tables](labs/history/restart/RESULTS.md) also cover a cheaper check that benefited less from the saved state.

On [three other projects](reports/release-windows.md), keeping the previous results sped up the same outline job by 1.29× on Requests, 1.51× on Flask and 2.68× on pytest. All 18 measured rounds favored reuse. For cheap byte and line counts on Requests, [1.9 ms of extra delay per handoff](labs/history/restart/transfer/RESULTS.md) would erase the median gain.

When the caller can stay open, the [live Git worker](labs/history/live/README.md) returns one full answer before receiving the next commit. Compared with a Python worker that already cached file results, keeping Git open and reusing directory objects gave [1.45× to 3.31× for outlines](reports/live.md) and 3.07× to 4.95× for counts. Both methods computed the same file results. The live reader won all 64 measured comparisons across four known histories and two jobs. A [batch given every commit in advance](labs/history/live/RESULTS.md) still won the outline comparison on this project's history.

What if all the files change? In [six generated histories](reports/replacements.md), the same reader won all 96 comparisons of complete eight-request runs. When all 32 files were replaced on every commit and each was 1 MiB, the advantage narrowed to 1.20× on counts and 1.12× on outlines. The [first outline response](labs/history/live/churn/RESULTS.md) was slower, 222 ms versus 212 ms. The files contain large, highly compressible comments.

## Use a known list to avoid evicting the next answer

When a [dashboard with 18 trays](reports/lookahead.md) had room for 16 answers, looking ahead cut calls from 844 to 206. The same replay took 1.52 ms against 5.17 ms for ordinary eviction and 3.23 ms for direct computation. Across the entire mixed suite, direct evaluation was faster. The [pointwise guarantee](benchmarks/changes/retest/window/README.md) covers evaluations at equal capacity. Planning also costs time.

## Plan a search once

When files have known costs, [an exact planner](labs/ranked_search/weighted/GUARDED.md) can protect a preferred search order and limit the work relative to the fastest of several orders. On a 338-file archive, [integer arithmetic](reports/planning.md) cut complete planning from 12.42 ms to 1.62 ms on CPython 3.15. The guarantees count bytes charged. The [search measurements](benchmarks/weighted-search/time/RESULTS.md) include a simpler method that was quicker on the actual queries.

What if the costs change? The [uncertainty audit](reports/uncertainty.md) shows why a common multiplier preserves a search guarantee while independent doubling can turn 9.14% extra work into 18.28%.

## Try two approaches on a single request

[race](benchmarks/race/README.md) alternates between equivalent generators. Giving the first method nine turns for every turn spent on the second limits extra generator advances to at most one per nine steps of the first method. Step lengths can vary, so elapsed time has no such bound. On a generated log with a marker near the end, equal turns took 82 µs against 993 µs for ordinary byte containment. With no marker, the same policy took 2.22 ms against 1.02 ms for containment.

When the searches cover the same positions, [sharing the remaining range](labs/shared_search/README.md) helped. On the same log shape this took 85.6 µs for a late marker against 1,011.8 µs for ordinary containment. A miss took 1,068.0 µs versus 1,064.6 µs. A native reverse search won the late case in 34.5 µs, and a native forward search won the early case. In the [wider test](labs/shared_search/FOLLOWUP.md), the shared approach beat both native directions on just 7 of 384 queries. It had little benefit on the 387 individual source files.

On [27 independently designed requests](benchmarks/independent-races/SUMMARY.md), sharing elapsed time instead of steps beat ordinary execution eight times on each of two seeds. It lost all 27 comparisons on each seed with the fastest method for that case. Use a single method when you have enough information to choose one.

## Delay expensive setup

[AdaptiveQuery](benchmarks/queries/README.md) decides when a sequence of requests justifies building an index. You supply two equivalent methods and their estimated costs. In a [mixed workload](reports/queries.md) with eight datasets and one heavily used dataset, it took 0.64 ms compared with 1.67 ms for preparing everything and 8.06 ms for always scanning. Preparing everything won when all eight datasets saw heavy use.

## Summarize a job history

~~~python
from speedups import IntervalIndex

jobs = IntervalIndex([(1, 5), (3, 7), (7, 10)])
stats = jobs.query(2, 9)
assert (stats.overlaps, stats.total, stats.covered, stats.peak) == (3, 9, 7, 2)
~~~

For 8,192 jobs and 256 wide windows, a blocked index took 9.59 ms including construction. A full sparse table took 13.57 ms and repeated sweeps took 888.94 ms. A direct sweep won on one query. See the [comparison](reports/intervals.md) and the [CSV example](docs/intervals.md).

## Repeated percentile queries

~~~python
from speedups import RangeIndex

ticks = RangeIndex([12, 8, 8, 150, 16, 90, 2])
assert ticks.median_low(0, 4) == 8
assert ticks.count(1, 6, 8, 90) == 3
~~~

For 256 wide windows over 32,768 integer samples, rebuilding the index and answering every query took 30.14 ms in plain Python and 3.33 ms with the optional NumPy batch path. A NumPy histogram took 9.25 ms, NumPy partition took 29.92 ms and sorting each Python slice took 339.93 ms. **Sorting won on short windows.** The [guide](docs/ranges.md) includes a command-line example, measured tradeoffs and the [individual trials](benchmarks/ranges-v04.json).

## Avoid repeated work

Use [SingleFlight](speedups/flight.py) when multiple callers can safely share the result of the same read. It limits simultaneous loads and keeps one request in progress for each key. A finite batch also removes duplicates before scheduling and restores the original order.

~~~python
import asyncio
from pathlib import Path
from speedups import SingleFlight

async def read(name):
    return await asyncio.to_thread(Path(name).read_bytes)

async def main():
    async with SingleFlight(read, concurrency=4) as files:
        first, second, third = await files.get_many(
            ["README.md", "pyproject.toml", "README.md"]
        )
        assert first == third
        print(files.stats.started)  # 2

asyncio.run(main())
~~~

From the repository root, Python 3.10 or later is enough to run this example. Install the package into a project with `python -m pip install .` or copy the [module](speedups/flight.py). See the [usage guide](docs/flight.md) for sharing boundaries, cancellation and caching.

## Shared reads of compressed data

The [benchmark](benchmarks/flight.py) decompresses local zlib blocks and hashes the original data with SHA-256. Each method receives the same 256 keys in the same order and has four workers. Every digest is checked. Here are median speed ratios relative to a bounded parallel worker pool that performs one load per request.

| Distinct keys | Independent loads | Shared loads | Group once with a dictionary | Join in flight | SingleFlight batch |
|---:|---:|---:|---:|---:|---:|
| 8 | 256 | 8 | 26.99× | 6.89× | 19.11× |
| 64 | 256 | 64 | 3.84× | 2.40× | 2.83× |
| 256 | 256 | 256 | 1.00× | 0.77× | 0.71× |

When the whole batch is known, grouping keys with a dictionary is a strong baseline and was fastest on the most repetitive input. In-flight sharing also works for callers that arrive separately. **For unique reads, prefer a plain worker pool.** The coordination costs extra time in that case.

[Recorded measurements](benchmarks/flight-v04.json) include the platform, work counts and times. Each input block contains 131,080 bytes before compression. The script excludes input generation, warms each method, randomizes execution order and uses five timed trials. The results describe one host and workload.

## Run it yourself

Use Python 3.10 or later. From a checkout, the core package runs directly with the standard library. To install it in a virtual environment, use `python3 -m pip install .`. The NumPy extension is optional and installs with `python3 -m pip install '.[numpy]'`.

~~~sh
python3 -B tools/verify.py
python3 -B benchmarks/flight.py
~~~

The [verification command](tools/verify.py) checks the package, the report index, local links, scheduling bounds and records from both sealed runs. Add `--labs` for the standalone checks or `--bench` to include their benchmarks and independent challenges too. Add `--native` to include [labs requiring a compiler or development libraries](labs/README.md).

Timing varies with hardware and system load. The tests check the work and output independently of elapsed time.

## More experiments

The [standalone labs](labs/README.md) cover other workloads. Each includes a reference check and a benchmark. Browse the list with `python3 -B tools/labs.py list`. The labs live in the source checkout and have their own requirements.
