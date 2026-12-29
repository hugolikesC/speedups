# A cheaper guess about which work to share

The leading proposal beat the portable two-stage method on **4,847 of 5,184** confirmation batches. Its total elapsed time was close to that of a simple dictionary. Both facts matter when deciding what to use. The first tells us there is room to improve a library routine. The second gives anyone with simple data a cheaper place to start.

## Where the idea came from

Consider a catalogue in which every row has its own identifier. Stripping the identifier can expose product names shared across thousands of rows. A program can save a costly calculation on each repeated name. But if every name differs, creating a table for all those answers takes time and memory without saving a single calculation. Can the program tell which job it received before it has paid for the whole table?

[Entry BJ](entries/BJ/candidate.py) makes a small bet on the beginning of a block. It checks a sample for repeated original items. After the first transformation it also watches for repeated intermediate values. With enough distinct values in a row at the start, it can switch to evaluating the rest directly. It handles blocks of at most 4,096 records. A new block gives the method another opportunity to change its mind. A run of unique names followed by many identical names can fool the test.

We put 99 submissions through the same probes and code reviews. We ranked the eligible proposals by the total time across 324 development jobs per interpreter drawn from 27 applications. The [five finalists](DEVELOPMENT.md), in order, were BJ, BI, S, X and AA. We published that choice before recording the confirmation measurements. The [plan](PLAN.md) specified that BJ would be the primary comparison. All five delivered every expected answer during confirmation. The applications come from a familiar collection. Holding back timings protects the choice within this pool.

## What the timing shows

The other 72 applications each contributed three seeds, three lengths and four levels of sharing on each interpreter. Every raw input in a batch was distinct. An intermediate occurred once, twice, six times or 24 times. The timer covered one complete call, including decisions, table construction and the full ordered result. The code was loaded and the inputs were already available. These are first calls on one Apple Silicon Mac, with no claim about starting a process or installing a package.

On CPython 3.13.18 the portable method used 1.669 seconds across the 2,592 calls. BJ used 1.329 seconds and won 2,458 times. On CPython 3.15.3 the corresponding totals were 1.682 and 1.384 seconds with 2,389 wins. The aggregate ratios were 1.255× and 1.215×. The biggest proportional gain came when all intermediate values were unique, at 1.426× and 1.385×. When each intermediate appeared twice, the gains narrowed to 1.065× and 1.030×. The [complete tables](RESULTS.md) retain a 25.01 millisecond loss on one job.

## What a different reference changes

Direct composition took about 1.67 and 1.66 times as long as BJ. Against the dictionary the ratios became 0.975× and 1.010×. BJ lost 2,108 and 2,000 individual comparisons against it. A handful of larger calls can outweigh many small differences. The dictionary control can compute every intermediate first because these test functions always succeed on these inputs. Handwritten implementations designed for individual applications used less than half of BJ's total time on both builds.

There is another reason to keep BJ experimental. A callback can raise `StopIteration`. The prototype detects a truncated map and raises `RuntimeError`, satisfying that part of the study contract. The original exception can disappear from the exception chain. The [library tests](../../../tests/test_map_stages.py) check that the cause survives. A replacement needs to preserve that detail and earn its own timings. These results cover exactly the entry that was selected. They do not transfer to a revised implementation.
