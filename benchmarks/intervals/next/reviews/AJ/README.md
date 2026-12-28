# Can a label printer reuse a partially traced cycle after a queue edit?

Run `python3 -B audit.py interval.py candidate.py` with paths to the two
reviewed modules in that order. The script imports both files and sends
each engine the same deterministic stream. It exits with an error on a
wrong return type, unequal answer, changed saved reply or exception.

## Queue and independent calculation

Each print job needs a continuous strip of labels. The state is the number
left on a roll, from 0 to 40. If the strip will not fit, the printer discards
the remnant and loads a roll of the size specified by the job. Loading
costs 11 ticks plus one per discarded label. Printing takes one tick per
label plus the feed delay of the station at the job's absolute position.
Repeating a job keeps that station.

A report gives the job count, elapsed ticks, sum of completion times and
total waste. Combining two reports shifts every completion on the right
by the elapsed time on the left. This makes the order observable. The
empty report is None. Jobs and reports are immutable and unhashable.
They raise on comparisons, truth tests, ordinary indexing and iteration.

The reference processes ranges one job at a time. It weights each duration
by the number of jobs still waiting, including that job. For repetitions
it calculates how many strips fit on the initial roll and on each new
roll. The first reload affects every remaining job. Each later reload
affects one full roll's worth fewer jobs, so an arithmetic sum gives the
total delay even for 2⁶³−1 jobs. The script also checks this formula by
direct stepping on every repetition of at most 100 jobs. Neither reference
calculation calls the engine, scan or join.

## Cases and observations

The ordinary queue has 53 jobs. It interleaves previews, batches,
overlapping ranges, local edits and clears. The adverse queue initially
uses the same job object at 207 stations. With demand two and roll size
17, stock 40 reaches stock seven after 25 jobs. Stock seven returns to
itself after eight jobs. A 24-job request stops just before seven.
A long request from seven then discovers the cycle. A second walk from
40 meets that cycle while a walk from 38 can link the same tail.

The adverse stream also repeats a short fallback request across a demand
change. It changes the cycle to a fixed point with duplicate edits, tests
an adjacent station, varies large counts beyond the reply and product
cache limits and visits more positions than the active cache holds.

| Queue | Queries | Repetitions | Replacements | Clears | Calls per engine |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ordinary | 74 | 54 | 19 | 5 | 152 |
| Adverse | 7 | 1083 | 4 | 3 | 1097 |

Both engines matched the reference on these streams. All 2,436 saved
query and repetition replies across the two engines still matched at the
end of their streams. Both queues use width five and one particular
family of state transitions. The checks do not establish correctness for
arbitrary transition graphs or measure performance. Cycling through more
active positions than the cache can hold may force repeated discovery.
