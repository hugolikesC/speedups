# A tailor-made function for each data format

[Read the short report](SUMMARY.md) · [See all 19,800 measurements by job](RESULTS.md) · [Recreate the study](PLAN.md)

Take 2,048 rows. Rank them using the two keys supplied by an application, keeping their original order when both keys tie. Ask for all the rows and then for just sixteen. The trial reverses those requests on alternate applications. Each row still has to be the same object at the expected position.

**Native** uses the same two-callback operation from the [0.22.0 release](https://github.com/hugolikesC/speedups/releases/tag/v0.22.0) for all 99 applications. **Specialist** can read fields directly or take advantage of the meaning of those fields. It represents 99 functions, each written by someone who knew the corresponding schema. The cost of writing them is outside the clock.

Three cases illustrate how to read the tables.

* In the [board game](entries/BS.py), reaching sixteen round-one awards proves that the rest of the input cannot change the result. The [generator](../ties/cases/confirmation/BS.py) guarantees one tier. The same rule would give wrong answers if a better tier were possible.
* The [glaze inventory](entries/BQ.py) still visits every record. It avoids computing the same weight from the same JSON ticket more than once in a call.
* At the [farm stand](entries/AP.py) the winning method changes when the request goes from sixteen rows to the complete list.

## Verify the archive

Run from this directory in a full checkout with Python 3.10 or later.

```sh
python3 -IBS contest.py verify
python3 -IBS tables.py --check RESULTS.md
```

The [plan and source were committed before timing](https://github.com/hugolikesC/speedups/commit/0208d770cc9bf9f5158340d5b4fc703089fbef9b). The [job manifest](jobs.json) contains input digests, the full reference order for each application, callback counts and the recorded schedules. For raw times, read [Python 3.13](py313.json) and [Python 3.15](py315.json). In each row the durations in nanoseconds correspond to that round's method order in the manifest. Offline verification does not need the native package. The [plan](PLAN.md) includes the commands for fresh measurements in two matching environments.

The [first application study](../ties/README.md) reserved 72 generators for confirmation. The specialists saw their individual formats before writing code. Changing the seeds tests new inputs for these familiar formats. It cannot tell us how well a method would transfer to unseen tasks.
