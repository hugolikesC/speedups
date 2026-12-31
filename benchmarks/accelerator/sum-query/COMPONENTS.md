# Reducing the setup cost inside one call

[New application results](SELECTION.md) · [Whole command](RESULTS.md) · [Development measurements](measurements/parts-313.jsonl) · [Selection](parts.py) · [Follow-up collector](parts_confirm.py)

Most of the small jobs in the installed study finished sooner using a Python loop. Here we ask which parts of an already imported solver can be made cheaper. These timings leave out program startup, imports, input conversion and preparing the tables. A smaller number here cannot by itself demonstrate a faster command.

## Comparing components

* A [tiny solver](tiny) handles a product of at most 4,096 source rows across the tables, with at most 128 rows per table.
* A [scalar solver](scalar) can omit the output grouping of a more general calculation. It supports the full query tree, including repeated columns, negative rows, empty tables and all six comparisons.
* A [reader](parsers) accepts a valid subset of the public syntax. The input must be an ordinary, valid, single-line comprehension with decimal integers, simple names and field indices. The reader experiments do not check that arbitrary text conforms to the public language. Do not use them to validate untrusted input.

For development, 12 readers and the general parser processed 72 public expressions. This includes the previously reserved applications, which were already open. For calculation, 24 general scalar methods and the earlier combination of independent and grouped reducers handled 24 familiar applications at six sizes. Twelve more solvers entered only the tiny bins. All comparisons used five shuffled repetitions on CPython 3.13. Selection used sums of medians within each bin, choosing the lowest total with code order as a tiebreaker. The timing for readers excludes evaluation, and the timing for calculation excludes parsing. We checked 336 cases per general calculation and 288 per tiny method before measuring.

| Job group | Development jobs | Choice | Standard µs in total | Choice µs in total |
| --- | ---: | --- | ---: | ---: |
| Valid source | 72 | [BW](parsers/BW) | 3334.501 | 407.497 |
| 1 possible selection or fewer | 24 | [AE](tiny/AE) | 457.251 | 59.208 |
| 2 to 16 | 41 | [BD](tiny/BD) | 1974.750 | 482.336 |
| 17 to 256 | 24 | [V](tiny/V) | 1690.541 | 572.916 |
| 257 to 4,096 | 7 | [V](tiny/V) | 501.418 | 164.125 |
| Other, maximum length at most 128 | 24 | [BW](scalar/BW) | 2414.084 | 1672.085 |
| Other, maximum length over 128 | 24 | [BU](scalar/BU) | 13827.171 | 10297.832 |

The four rows by selection count apply only if all tables have at most 128 rows. Counts precede filtering. This development comparison omits the cost of choosing among methods. The labels above correspond to independent submissions in each folder.

## Fixed decision for new inputs

Reserve 24 more applications, each a filtered calculation with two through five tables. Freeze the choices above before reading any of them. For each, measure one source read and five calculation jobs, at 1, 2, 4, 64 and 1,024 rows per table. Compare in these groups, separating readers from calculation.

* P and R read valid text using BW and the public parser, respectively.
* A calculates the product and maximum table size as needed, selects a method and runs it. Include this selection in the time.
* B uses the original grouped or independent calculation. F always uses the scalar BU method. For all three the input is an already parsed tree and valid tuples.
* D uses the actual Python comprehension on the input dictionary for the three smallest row counts. The other methods have already parsed the formula, so this comparison favors methods A, B and F. D needs no parser.

Use the sums of medians of 11 interleaved calls. The second pass reverses job order and the within-job order and changes from CPython 3.13 to 3.15. Require at least a twofold ratio versus B in every size and both passes, without a single loss above 10%, for a broad claim. Score the reader separately against R on the same rule. Keep the F and D comparisons even if they outperform selection. None of the results authorize replacing the public parser with a reader for trusted syntax.

## Reproduce the development comparison

From this directory in a trusted checkout, with Python 3.13 and 3.15 on the path, use

```sh
python3.13 -IBS -bb parts.py --check
python3.15 -IBS -bb parts.py measurements/parts-313.jsonl --inputs
out=$(mktemp -d)
python3.13 -IBS -bb parts.py "$out/development.jsonl" --measure
```

For the second comparison, the collector requires a sealed manifest and new workloads. It uses the saved development selection. A local development run may give different winners.


## Check the new comparison

The [choices](https://github.com/hugolikesC/speedups/blob/21fe676de6944029c3adf30acdec3503774a7047/benchmarks/accelerator/sum-query/COMPONENTS.md) and the [reserved manifest](https://github.com/hugolikesC/speedups/blob/196790d53216f90d489078dee48bc8386be09ee8/benchmarks/accelerator/sum-query/PARTS.txt) were fixed before the new inputs were read. The manifest uses the same file order and hashing as the [earlier query trial](README.md). Run these commands from this directory, with a fresh output folder for any new measurements.

```sh
python3 -IBS -bb parts_audit.py verify --inputs
out=$(mktemp -d)
python3.13 -IBS -bb parts_confirm.py 1 "$out/one.jsonl"
python3.15 -IBS -bb parts_confirm.py 2 "$out/two.jsonl"
```
