# The first public map call with a bundled wheel

Read the [full results](RESULTS.md) alongside the separate [fresh interpreter results](../installed/RESULTS.md). The [plan](PLAN.md) asks how much work remains **after importing the library and native extension**. Each of the 99 applications gets 60 fresh batches. The paid operation includes looking up the API and callback, any choice to reuse duplicate answers, and returning every result in order.

Read the sum against Direct first. Above one favors `map_bundled`. Inspect the tiny, unique and changing cases, then compare with `map_once`, a dictionary and the author's specialist. Best is the fastest alternative on each job in hindsight. The loss table gives the opposite ratio to show slowdown factors. This study excludes process and extension startup. It offers no guarantee on a different job, interpreter or machine.

## Validate an archive

Run in `benchmarks/accelerator/first-bundled` in a trusted full source archive with Python 3.10 or later. These checks use only the standard library and the [original applications](../first-maps/entries/). They require neither native code nor Git history. The synthetic tests use artificial clock values.

~~~sh
python3 -I -B -S -bb check.py
python3 -I -B -S driver.py --verify py313.json py315.json
python3 -I -B -S tables.py py313.json py315.json --check RESULTS.md
python3 -I -B -S tables.py py313.json py315.json --jobs A
~~~

Replace A with any qualifying slot. Each raw `entries[code].rows` list follows the registered job order. Pair each method in `order` with the corresponding value in `ns`. Integers are unrounded nanoseconds and strings identify failures. The SHA-256 of each canonical JSON record is stored in its envelope. Archive checks can detect inconsistent evidence. They cannot certify how a timer ran or how a library was built.

## Replay outcomes with trusted native wheels

Set the shell variables `W313` and `W315` to paths of local arm64 macOS platform wheels for regular CPython 3.13 and 3.15. Wheel versions and binary hashes can differ for a rebuild. The wheel must match every locked Python and C source. A native binary executes with your permissions, so supply only trusted files.

~~~sh
python3.13 -I -B -S driver.py --check --wheel "$W313" --only A B C
python3.13 -I -B -S driver.py --replay py313.json --wheel "$W313"
python3.15 -I -B -S driver.py --replay py315.json --wheel "$W315"
~~~

Replay regenerates the supplied and expected tuples, repeats the complete calls and compares outcomes. It collects no times. The driver extracts only the registered package and checked extension to a temporary directory. It never downloads, builds or installs an engine.

## Repeat a recording

Use a separate clean directory for new output files. The existing [source lock](sources.json) covers all measured sources, the application registry, the plan, generators, checks and tables. To reproduce that lock from scratch, start in a copy without `sources.json` and run `python3.13 -I -B -S driver.py --freeze --package /path/to/speedups`. Supply the package folder containing `first.py` from the [registered revision](https://github.com/hugolikesC/speedups/commit/5343073ba3b993817796d9cdc3b8dc14bacf8585).

Use separate processes on the same Mac and run one recording at a time. Keep `PYTHONHASHSEED` visible to the interpreter. The recording commands therefore omit `-I` and `-E`.

~~~sh
export PYTHONHASHSEED=473933
python3.13 -B -S driver.py --measure --wheel "$W313" --out new313.json
python3.15 -B -S driver.py --measure --wheel "$W315" --out new315.json
python3 -I -B -S driver.py --verify new313.json new315.json
python3 -I -B -S tables.py new313.json new315.json --out NEW.md
~~~
