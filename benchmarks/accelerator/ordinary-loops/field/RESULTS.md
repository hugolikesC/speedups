# When a first call buys nothing

**Of 24 new programs, zero used an automatic shortcut in 0.37.** Every size and both seeds went through the original Python function. Version 0.36 also missed every one. A separate implementation written for each task could often save substantial time. At the larger setting the plain functions together took 2.57 to 2.79 times as long as those tailored implementations in an existing interpreter.

[Tables including individual losses](TABLES.md) · [Every sample](measurements) · [Original plan](PLAN.md) · [Short account](SUMMARY.md)

## What the zero means

The [source snapshot](../routes/candidate.sha256) was fixed before using these [applications](applications) to examine its coverage. The earlier tests had shown 47 of 48 functions taking a shortcut on long inputs. Those authors had been given specific patterns to write. Here the authors had questions to solve and could choose their approach. These are synthetic problems commissioned for the project. Several deliberately concern subjects the library handles. The collection cannot estimate how much ordinary Python software is eligible.

The [specialists](specialists) could inspect the matching programs. They were written separately and without timing feedback. Neither their development effort nor the cost of deciding which specialist to call appears on the clock. They are examples of available alternatives, with no claim of optimality.

## What the clocks include

The table gives the range across two passes each on CPython 3.13.18 and 3.15.3 on one Apple Silicon Mac. Each number divides the sum of 24 plain medians by the sum for the alternative. Values below one mean the alternative took longer. The size is a generator input, so a task can do much less work than its size suggests.

| Size | Boundary | Fresh 0.37 wrapper | Specialist |
| ---: | --- | ---: | ---: |
| 64 | In memory | 0.0866–0.1121× | 1.1885–1.2687× |
| 64 | Launch, empty bytecode | 0.9528–0.9847× | 1.0467–1.0647× |
| 64 | Launch, prepared bytecode | 0.9489–0.9852× | 1.0633–1.1149× |
| 100,000 | In memory | 0.9303–1.0218× | 2.5723–2.7879× |
| 100,000 | Launch, empty bytecode | 0.9540–0.9737× | 1.1086–1.1263× |
| 100,000 | Launch, prepared bytecode | 0.9660–1.0137× | 1.1470–1.2348× |

Neither wrapper met the 1.10× rule in both passes at any boundary on either interpreter. At 64 the new wrapper added 53 to 73 microseconds per in-memory job on average. At 100,000 it sometimes appeared slightly ahead even though it always ran the same function after inspection. Small timing differences on these inputs cannot be attributed to skipped work.

The specialist cleared the rule in memory at both sizes and on launch only at the larger size. On the 100,000 setting it won 21 to 23 individual comparisons in memory per pass. Each new process imports a module as delivered. The ordinary and wrapped modules also contain fixture generation and a small reference function, often with extra imports. The specialists can omit these. Launch ratios therefore describe the complete supplied programs. Use the in-memory comparison to isolate the calls.

## Two examples worth reading

- [Open bins](applications/G/workload.py) grow along all three dimensions. The [specialist](specialists/G/specialist.py) subtracts the cavity algebraically. The cubic terms cancel, leaving a quadratic whose sum needs just one exact division. The original wrapper could recognise neither the moving dimensions nor the final arithmetic together.
- [Housing lots](applications/CO/workload.py) already use a triangular number and the length of a range. At 100,000 this direct solution still does very little. The [specialist](specialists/CO/specialist.py) lost to it on both interpreters in both in-memory passes. Adding a reader makes the cost of a very short function especially visible.

## Reproduce or inspect

Run from this directory with assertions enabled. The verifier recreates the input digests, answers, source identities, routes, schedules and derived tables. It checks the archived measurements without rerunning a clock.

```sh
python3 -IBS -bb check.py
python3 -IBS -bb audit.py verify
```

To collect new data run both turns with each interpreter in a separate output directory. Keep the archived files unchanged.

```sh
for python in python3.13 python3.15
do
    "$python" -IBS -bb measure.py --turn 1 --dest new
    "$python" -IBS -bb measure.py --turn 2 --dest new
done
```

There are 672 input checks per interpreter. They include a reference on small cases, comparisons with both wrappers and the specialist, and checks for changed arguments. Timings cover 2,304 in-memory calls and 4,608 process launches. Each job has three shuffled blocks of four methods. Pass two changes the seed and reverses the job and method order. The launch clock starts before spawning Python and ends after exit, including input, output and imports. Bytecode is absent with writes disabled or prepared on other inputs. File pages can remain warm. Neither clock includes installation, fixture generation, JSON encoding or result checking.

These jobs become development examples once inspected for changes to the wrapper. [The next comparison](../combinations/PLAN.md) separates them from newly written applications.
