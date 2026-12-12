# Four numerical batches for ordered evaluation

`cases.py` is the complete fixture module. It uses CPython 3.10+ and the
standard library. Call `cases(seed)` with an integer. Each yielded tuple
contains a name, a pure unary function, a zero-argument factory and an
optional key projection.

```python
from cases import cases

for name, fn, make_items, key in cases(271828):
    items = make_items()
    result = [fn(x) for x in items]
    print(name, len(result))
```

Factories reconstruct equal lists with fresh items, including each byte
string, text string, mutable list and coordinate tuple. They never prehash
items or evaluate the function. Answers are exact integers. A missing
projection means the item itself is the dictionary key. Equal keys permit
reuse within a batch. Preserve input order and leave the items unchanged.

| Name | Items | Operation | Key | Independent check |
| --- | ---: | --- | --- | --- |
| `h-contrast` | 2,048 | Scaled grayscale variance | Tile bytes | Squared differences over every pixel pair |
| `h-morton` | 2,048 | Morton code of a grid coordinate | Unique hexadecimal text | Successive quadrant subdivision |
| `h-excursion` | 1,800 | Largest contiguous sum, allowing empty | Tuple of samples | Sum every possible interval |
| `h-paths` | 96 | Shortest grid path count | Sorted absolute displacements | Add counts from adjacent grid cells |

## Reproduce

```sh
python3 -B check.py --seed 271828
python3 -B check.py --seed 271828 --timings
python3 -B check.py --seed 271828 --csv
```

The first command checks all positions and boundary examples. It also
checks repeatability, fresh object identity, exact result types, dictionary
reuse, call counts and input preservation. The second prints timing medians.
The third writes raw CSV to standard output.

`measurements.csv` records one run of the third command on CPython 3.15.0.
Each row pairs a direct scan with one fresh dictionary scan. The `first`
column gives their execution order. Times include lookup, projection where
used, dictionary setup and output construction. Factories and checks are
outside the timers. Each method receives its own fresh list. The 11 rounds
shuffle the batch order and method order. See [the results](SUMMARY.md)
for measured advantages, slowdowns and limits.
