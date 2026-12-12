# Preparing fixed JSON labels with a natural merge sort

This drop-in `rows.c` changes how `_fastrows.make(names)` prepares the label
order. It starts from `benchmarks/pipeline/accelerated/native/rows.c` in
the speedups project. The JSON quoting routine, value checks, updates,
assembly, clearing and writer lifetime code are unchanged.

## Keeping the original positions

The constructor first checks every label is a plain string. An invalid
class therefore still takes precedence over a duplicate. The resulting
permutation contains the original tuple indices. It uses the writer's
existing integer fields, avoiding a position dictionary, boxed indices
and a separate Python list of labels.

A scan finds strictly increasing or decreasing runs in Python code point
order. Ascending input needs no moves. For a descending run the writer
reverses its indices. It then merges adjacent runs in pairs. Each merge
saves the left run in unused prefix slots. While left items remain, the
write position stays behind the next unread right item. An equal label
is caught within a run or when two equal heads meet during merging.
Only after the whole order is known does the writer call the original
encoder on each label in sorted order.

## Comparing fewer strings

For 16 or more runs the writer skips the shared prefix and prepares an
integer key once per label. The key begins with one full
21-bit code point. The remaining space holds seven-bit digits. On a
64-bit build this gives up to six extra characters. A digit of 127 or
greater becomes 127 and terminates the key. Unused places are zero.

The first unequal digit orders two keys exactly as the underlying text.
Truncation, saturation and embedded NULs can create ties. Every tie goes
to `PyUnicode_Compare` on the original strings. With fewer runs all keys
start tied. Native bytes are used only to test equality of same-width
prefixes. A supplementary character and a surrogate pair remain distinct
even when their ASCII JSON spellings coincide.

## Costs and limits

With `n` labels and `r` runs, ordering takes `O(n log(r + 1))` comparisons,
linear for monotone input. The optional prefix pass reads at most a
linear amount of label text. A full comparison can still scan long
common prefixes, and many tied keys can make the extra pass unhelpful.
The run threshold is a heuristic. Sorting needs no new workspace allocation.
Every label still has to be quoted. Applications that reuse one writer
for many calls may see little change in total processing time.

## Build and check

Use GIL-enabled CPython 3.10 through 3.15 and a C11 compiler. In a private
build directory, put these files beside a copy of the original native
`build.py`. Its output directory must be new or empty. On macOS or Linux,
run the following with the same interpreter for both commands.

```sh
python3 -B build.py out
PYTHONPATH=out python3 -B -bb -X dev check.py
```

The focused check compares complete snapshots, exercises key ties and
run boundaries, verifies class and duplicate errors, and simulates a
failure partway through label quoting. It also checks that successful
and failed constructors release their input labels.
