# Add a formula over every combination of rows

A workshop has a list of frame measurements and a list of paint prices. How much would it cost to make one frame in every available finish? For each frame, multiply its paint requirement by each price and add the answers. The total is also the sum of all the requirements times the sum of all the prices. There is no need to build a row for each combination.

This experiment extends the same idea to integer polynomials. It preserves correlation within one row, so summing each column separately would be wrong for a product of fields from the same table. The [reference program](model.py) groups each term's fields by input table. Each local sum is a moment, such as the sum of width times height across actual frames. A table missing from a term contributes its row count.

## Contract

Each of one to eight independent tables is a tuple containing at most 65,536 rows. Each row has four plain integer fields. Each combination picks a single physical row per table. Duplicate selections count. If any table is empty, the total is zero. The output is one exact Python integer. No rounding or floating point is involved.

A formula is an integer literal, a field reference `("col", table, field)` or `(operator, left, right)` where the operator is `+`, `-` or `*`. Indices start at zero. Fields and literals run from −1,000,000 through 1,000,000. Use at most 127 nodes, 32 levels and 256 terms before collecting like terms. Count a leaf as one term. Add term counts for addition and subtraction, multiply them for multiplication. The study functions expect valid inputs.

```python
from model import oracle

frames = ((2, 3, 0, 0), (4, 5, 0, 0))
paints = ((7, 0, 0, 0), (11, 0, 0, 0))
area = ("*", ("col", 0, 0), ("col", 0, 1))
cost = ("*", area, ("col", 1, 0))
assert oracle((frames, paints), cost) == (2*3 + 4*5)*(7+11)
```

## Check correctness and inspect selection

```sh
python3 -IBS -bb check.py --extra
python3 -IBS -bb screen.py measurements/development.jsonl --inputs
```

The [check](check.py) compares all 24 methods with explicit enumeration on 500 generated small cases and [192 targeted cases](challenges). A separate calculation checks 2⁹⁶ implicit combinations using a known formula. The familiar [applications](applications) add four sizes apiece. Use Python 3.10 or newer. Run in this folder with the trusted source tree.

## Freeze before the second set

[Development records](measurements/development.jsonl) · [Collection program](screen.py) · [Confirmation schedule](confirm.py)

The screen used 24 implementations on the 24 familiar applications at sizes 5, 512 and 4,096. Three shuffled rounds within each job give 5,184 function timings on CPython 3.13. The two lowest sums of file medians were 21.303 ms for [BH](python/BH/candidate.py) and 21.541 ms for [CR](python/CR/candidate.py). Select BH and retain CR as a close rival. The difference at this stage is too small to conclude BH will be faster elsewhere.

The SHA-256 of the reserved manifest is `b4071285f8d31c8c5107913208fd9cf6bed0c2bd28d3efa9b95183f04ea93701`. Sort all 24 generator folder names in ASCII order. Within each folder take README.md, check.py and workload.py in that order. Each manifest line is the file's lowercase SHA-256, two spaces, the folder name, a slash, the filename and LF. Verify this fingerprint before opening the files for integration. The generators follow the same brief and come from the same project. They are additional synthetic cases, not an independent replication.

* Test every familiar and reserved application at sizes 4, 96 and 8,192. Use the exact generators, seeds and block order in [confirm.py](confirm.py). Keep the two sets separate. Term counts and combination counts can vary substantially at the same size.
* Compare the selected BH with CR and the generic factorized [reference](model.py). On familiar jobs include the [specialists](specialists), whose authors could hardwire the formula structure and table count but had to accept arbitrary row values and lengths. On all size-four jobs include full enumeration. Do not time or extrapolate larger exhaustive products.
* Make seven calls per method per job in shuffled blocks. Reverse both job order and the entire sequence of calls within each job on a second pass, using CPython 3.13 and 3.15 in that order. Time the full function including planning and all scans through the returned integer. Do not time generation, imports, correctness checks or interpreter startup. Work on immutable in-memory tuples without retaining a query plan across calls. Data, bytecode and the interpreter may be warm. The measurements cannot establish cold executable performance.
* Report ratios of summed per-job medians, wins and losses against each rival. A broad twofold improvement requires at least 2× over the factorized reference on all three reserved sizes on both passes, no reserved job more than 10% slower than that reference and aggregate parity or better with CR on both passes. Retain all losses against hand-specialized formulas. A reduction in the number of arithmetic operations is not a measured elapsed-time ratio.
