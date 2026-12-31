# Turn a few assignment lines into one exact update

A delivery adds two crates to the stock, then staff record how many crates are on hand. Start with three crates and a running count of five. The lines `x += 2` followed by `y += x` leave five and ten. Writing `x, y = x + 2, y + x` leaves five and eight. A shortcut that changes when a line sees a value has already lost the answer on the first step.

The [earlier schedule calculator](../periodic/README.md) can jump through many repetitions if it knows how one step changes every field. This experiment starts a little earlier, with the lines of a valid update body. Each call must recover the effect of those lines and produce the final fields. It cannot store a plan for the next job. The code reads the input as a description of arithmetic without executing it.

## One big integer can describe a complete row

For a fixed set of initial fields, each new field is a sum of constant multiples of the original values plus a constant offset. Addition and subtraction keep this form. Multiplication by a constant does too. The [reference reader](model.py) can recover the offset by starting all fields at zero, then find each coefficient by setting just one initial field to one and subtracting the offset. These tests of the formula can run together on a small vector.

Both finalists use a different representation. Give each initial field a distinct power of 2³². Reserve the units place for ordinary constants. Each calculation now works on a single large integer representing the entire row. Carries can temporarily cross the boundaries between coefficients. Once the calculation is complete, the stated bound of a million on each coefficient leaves room to separate the signed values exactly. Multiplying two expressions that both depend on fields would invalidate this shortcut. That operation lies outside the study.

For a parallel assignment the reader computes every right side before updating any name. After one line the new values become available to the next one. The resulting matrix can be applied repeatedly using powers of two. The [development comparison](CHOICES.md) selected BH and BU from 24 readers on 96 familiar programs. Less than one percent separated their totals.

## How many updates pay for a read?

On 24 reserved jobs at 200,000 updates the literal Python loops took 441 milliseconds across the job medians. Reading the assignments and jumping to the answer took 1.46 milliseconds. On the second pass the totals were 370 and 1.20 milliseconds. The ratios were **302.46× and 307.67×**. At 4,096 repetitions the gap was 7.64× and 6.61×. Every one of the 24 jobs at both sizes improved in both passes.

For twelve steps the direct loops won all 24 jobs. At the large size the independent reader using the same jump method took 1.99× and 2.04× as long as the selected method. The second finalist took 1.03× and 1.01× as long. Most of the gain over an ordinary loop came from skipping repetitions. On 24 familiar large problems, shortcuts written for each individual formula beat the general method every time.

At 10¹⁵ steps, the mean job medians on the reserved group were 101 and 100 microseconds. No direct loop was timed at that length. The requested step count alone yields no measured speed ratio.

The [full record](RESULTS.md) includes 8,160 correct calls after the 6,912 development calls. Each method ran five times per job with orders reversed for the second pass. We used two Python versions on one Apple Silicon Mac. These are calls inside an interpreter with initial values and valid text in memory. The timing includes constructing and applying the update. It excludes imports and preparing and checking the examples.

The readers assume a restricted grammar and bounded coefficients. They have no obligation to reject malformed input. A public interface accepting new text would need to check those conditions before relying on packed arithmetic. Its validation cost would belong in a new comparison.
