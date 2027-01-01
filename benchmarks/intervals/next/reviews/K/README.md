# Checking editable reductions with warehouse records

Run with Python 3.10+ and two trusted source files.

```sh
python3 -B audit.py path/to/interval.py path/to/candidate.py
```

Each engine receives the same ordered requests. A separate model checks
every reply immediately and checks saved pairs again after later edits and
clears. The script exits unsuccessfully on a mismatch. Job and report
objects reject comparison, hashing, truth tests and mutation. The checker
distinguishes integer labels from booleans even inside an ordered record.

## Conveyor

A carousel advances through active bays. Positions above the active range
move down one bay without transferring stock. The absolute job index sets
the direction of rotation and affects the transfer size. Reports retain
the signed change, prefix extrema, sum of running balances and endpoints.
Joining two reports shifts every right-hand balance by the left total.

The oracle walks ordinary ranges literally. For a long repetition it
counts visits to each bay by arithmetic progression. Each transfer
contributes to every subsequent running balance including its own. This
checks counts through 2⁶³−1 without using the evaluator's cycle summaries.
The formula also agrees with 684 small literal walks. Calibration covers
4,313 distinct position and state pairs before later edits change jobs.

## Manifest corrections

The second workload emits every nonzero row in order. A fully silent
piece contributes `None`. Both shapes exercise all nonempty subsets of
an initial edit set. Adjacent edits cross leaf depths. Short reads leave
pending edits in place, then an indexed read crosses a saved gap. Another
edit moves outside the tracked set while staying in a changed block.
The smaller shape also changes a majority of blocks.

## Outcome

| Stream | Queries | Repeats | Edit batches | Clears |
| --- | ---: | ---: | ---: | ---: |
| Conveyor | 86 | 307 | 36 | 4 |
| Manifest with 83 rows | 150 | 34 | 46 | 1 |
| Manifest with 14 rows | 42 | 10 | 20 | 1 |

Both engines passed 737 requests each, including 629 saved replies
apiece. Four deliberately malformed replies failed the checker in
isolation. These bounded examples leave other state graphs and edit
schedules open. Shifting corrections can repeatedly discard saved gaps.
The audit measures neither runtime nor memory.
