# Does the packaged BytePair preserve the archived timings?

The question is how the Python wrapper changes the cost of a scan with the
same native code and input. A separate comparison against direct built-ins
checks whether using either wrapper helps. This is a small, descriptive
experiment on a new settings export. There is no pass threshold.

## Reproduce

Use the matching checkout and run these commands in this directory. Use
Python 3.10 or newer. Recording requires a trusted macOS or Linux host with
a local C11 compiler named `cc`. The Python package is imported straight from
the checkout. Replay needs only Python and the matching source and plan files.

```sh
python3 -I -B -S trial.py --out first.json
python3 -I -B -S trial.py --verify first.json
# Choose a second interpreter for another recording.
python3.15 -I -B -S trial.py --out second.json
python3 -I -B -S trial.py --report first.json second.json
```

Each output path must be new. On macOS, if the toolchain needs an explicit
SDK path, first run `export SDKROOT="$(xcrun --show-sdk-path)"`. Add
`--quick` to `--out` for a smoke check with just the three smallest buffer
sizes, two iterations per trial and a 132,451-byte file. Reports reject mixed
smoke and full records.

## Four ways to count

* **Direct** uses the object's bound `count` once for identical targets,
  twice otherwise. It accumulates duplicate counts once, returning that sum
  twice. Prefixes pass start and stop offsets without copying.
* **Builtin** calls the package's `BytePair` without a library.
* **Archive** uses [the archived wrapper](../bytepair.py) with the library.
* **Package** uses [the package wrapper](../../../../../../../speedups/bytepair.py)
  with the very same library.

The library comes from a single build of the packaged `pair.c` in a temporary
directory with `-O3 -std=c11 -fPIC` and `-dynamiclib` on macOS or `-shared` on
Linux. Both C copies have the same SHA-256. Both native configurations switch
to built-in counts below 2,048 **selected** bytes. Here the package can save
a second pass for equal targets. Above the cutoff the two wrappers differ in
how they pass addresses to C. In particular the package holds a scoped
memoryview while scanning a mutable array. Inputs stay unchanged and are
used by one thread.

## Fixed inputs and order

Repeat and truncate a UTF-8 export of 1,024 settings sections. Each section
gives a numbered preset, a rotating label, two dimensions, a boolean and a
blank line. The target pairs are LF with the equals sign (10, 61) and LF with
itself (10, 10). Count occurrences in the raw bytes.

Cross both pairs with plain `bytes` and `bytearray`, full calls with the length
omitted and explicit prefix calls. Select 512, 2,048, 4,096, 65,536 and
1,048,576 bytes. Prefix cases append 1,024 copies of the four bytes LF,
equals sign, NUL, exclamation mark outside the selected region. Each of these
40 cases uses one object across all four methods. The respective loop counts
are 2,048, 2,048, 1,024, 64 and 4.

Two additional cases scan the same temporary file once per trial, one case
per pair. Its 4,195,683 bytes leave a 1,379-byte final prefix after 64 full
64 KiB blocks. An untimed read for hashing primes the file before each case.
Every method opens, reads with an unbuffered file into a fresh reusable
bytearray, and closes the file inside its trial. This measures a primed
local file. Filesystem caching and physical I/O can differ elsewhere.

In each case all four methods get one measured warmup and eight scored
rounds. Relabel the four methods by case with a deterministic permutation.
In the scored rounds each method occupies each slot twice and each ordered
pair of different methods occurs twice as consecutive calls within a round.
The script fixes input order and stores every execution order.

## Timing and evidence

Use `perf_counter_ns` around one trial, including the Python loop and answer
accumulation. Data generation, input hashing, method selection and checking
the totals happen outside that clock. Method binding for the buffer loop is
inside it. Report each method's median of eight elapsed times divided by the
loop count. Divide those medians for ratios. Positive package minus archive
deltas mean additional time per scan. A win uses strict inequality on the
unrounded medians. The warmup appears separately in the raw record. Repeated
scans can favor warm CPU caches. Small deltas and near ties may reflect
clock noise, specialization or call order. The rounds share one process and
do not measure independent deployments.

Report three setup costs separately from scan times. Build includes the
compiler subprocess. Load is the first explicit `ctypes.CDLL` call for that
build after importing `ctypes`. Keep the handle alive for all trials.
Constructor times include binding through the wrappers with the library
already open. Their fixed order is builtin, archive, package for distinct
targets then equal targets. Imports, compiler identification, directory
setup and symbol checks on the first handle are outside these clocks.
These are single observations and cannot predict cold startup in general.

The runner pins SHA-256 hashes of both wrappers and C sources, checks the
package's import location and records hashes of the plan, runner and built
library. A separate reference weights each target position in one tile by
its number of appearances in the selected bytes. This avoids any calls to
the counting implementations. Hash the full storage and selected bytes
before and after every case, checking against an incremental hash of the
tile repetitions. Validate both accumulated totals for every method, warmup
and round. The offline verifier re-derives inputs, hashes, order, iterations
and exact expected sums, and checks positive clocks and the canonical JSON
digest. It neither runs a compiler nor loads a library. Digests detect
accidental changes. They cannot authenticate a recording or prove a clock
reading.
