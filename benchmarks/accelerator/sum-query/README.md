# From an ordinary comprehension to a checked whole command

A programmer might write `sum(o[0]*q[2] for o in orders for q in offers if q[1]>=o[3])`. The [published Python package](https://github.com/hugolikesC/speedups/releases/tag/v0.24.0) accepts this limited notation as text. It can group matching rows, look up cumulative sums at thresholds and evaluate products without visiting every possible combination. Each program still has to start, import code and read the input. Can the savings repay all of that in one call?

[4,000-character summary](SUMMARY.md) · [All 5,160 commands](RESULTS.md) · [Reserved jobs](new) · [Document design](DOCUMENTS.md) · [Document results](TRANSFER.md) · [Case study](corpus/SUMMARY.md) · [Selection and parsing](SELECTION.md) · [Second cutoff test](BOUNDARY.md)

The checked command gained 2.193× and 2.011× in aggregate on the large reserved jobs. It lost most individual comparisons across all three sizes. A separate four-list control gained 77.74× and 70.62× at 96 rows per list. The [predeclared plan](https://github.com/hugolikesC/speedups/tree/3fc3db30bd65499463deac91075352deef1d895e/benchmarks/accelerator/sum-query) predates the opening of the reserved set.

[Interface and examples](../../../docs/sums.md) · [Programs](applications) · [Handwritten competitors](specialists) · [Small tests](challenges)

## The comparison

Each [worker process](run.py) reads a prepared JSON file and turns its tables into Python tuples. Every method loads the same application module with the source expression and the author's direct function. The specialist additionally imports its own implementation. The accelerated commands import the released package. Each exits after writing one integer and a newline.

| Method | What it runs |
| --- | --- |
| D | The author's actual Python generator expression inside the built-in sum |
| A | `Accelerator().sum_query` with default validation of table fields |
| U | The same public query with `check=False` on prevalidated rows |
| X | A hand-optimized solver for one known formula, only on familiar jobs |

The direct expression and the string describe the same calculation. The text parser checks syntax, term budgets and comparison shapes. U skips the row walk and still requires valid inputs. This program does not execute the text, transform arbitrary Python code or speed up all loops.

## Predefined decision

The package is [version 0.24.0](https://github.com/hugolikesC/speedups/tree/0e672050334076ebb7bc30cc3c390bd451d9f935). Use the portable wheel in separate fresh virtual environments running CPython 3.13 and 3.15. The executable path passed to the parent must remain inside the corresponding environment. The imported modules are checked by version and their fingerprints recorded. The [collector](confirm.py) fixes the seeds, orders and sizes.

* Take the 24 familiar generators and 24 additional generators. Within each set test three sizes per application. For three tables use 4, 72 and 300. For four tables use 4, 24 and 72. The last two sizes approximate similar possible products at the two dimensions. Generators can use unequal lengths and filters can prune most choices. Record actual lengths and products.
* Separately test a [controlled example](control.py) with four independent equally long tables at lengths 1, 16, 64 and 96. The reference here also has a simple closed form. Never pool it with the application results.
* Shuffle all jobs, then run five complete shuffled blocks per job. In the second pass reverse job order and the complete sequence for each job. Switching Python at the same time tests sensitivity to both changes together. These are two passes on one machine.
* Start the clock just before calling the subprocess. Stop after collecting its output and exit status. Check every output byte against an exact answer. Include Python startup, installed imports, application imports, JSON input, conversions, query setup, computation and output. Exclude building or installing the wheel, generating the data, writing the prepared file and validating the reply. OS caches may be warm and the installed package may have bytecode. No daemon or previously fitted model is used.
* Require a complete answer and keep all losses. Report each size, both passes and the numbers of jobs won or lost. Compute ratios of summed per-job medians. The main comparison is D/A on 72 reserved jobs. A broad win requires at least 2× at each reserved size in both passes without any reserved job taking over 10% longer than D. Report U and the familiar X separately. A large win against D alone does not establish a win against expert arithmetic.

The reserved set’s manifest SHA-256 is `910ceab7b48b8772729256805df5d6ebaede4098942798f75b857d71a69bb4d3`. Sort the 24 folder names in ASCII order. In each folder use README.md, check.py and workload.py in order. Write the lowercase SHA-256, two spaces, the folder name, slash, filename and LF. Verify this digest before opening the files for integration. The applications are synthetic. The authors worked from the same constraints and the reserved cases are not an outside replication.

## Run the test

Start from a trusted checkout in this directory. Put the 0.24.0 portable wheel and its checksums in a separate directory. Use isolated virtual environments with only this wheel and the standard library. The parent can run from the checkout and checks a second exact calculation when building answers. A normal run includes several literal loops over millions of selections.

```sh
python3 -IBS -bb check.py
out=$(mktemp -d)
python3.13 -m venv "$out/first"
python3.15 -m venv "$out/second"
"$out/first/bin/python" -m pip install --no-index --no-deps "$wheel"
"$out/second/bin/python" -m pip install --no-index --no-deps "$wheel"
python3.13 -IBS -bb confirm.py 1 "$out/first/bin/python" "$out/one.jsonl"
python3.15 -IBS -bb confirm.py 2 "$out/second/bin/python" "$out/two.jsonl"
```

Set `wheel` to the verified portable wheel path before running the install commands. For a quick local test before collecting readings, use `--smoke` and a fresh output path. It selects five known jobs without opening the reserved set.

## Check the stored results

The [audit](audit.py) reads [pass one](measurements/source-1.jsonl) and [pass two](measurements/source-2.jsonl), checks timing schedules and manifests and rebuilds the table. The optional input check also regenerates all applications, input fingerprints and expected answers. Neither option repeats timed commands.

```sh
python3 -IBS -bb audit.py verify
python3 -IBS -bb audit.py verify --inputs
python3 -IBS -bb check.py --folder new
```
