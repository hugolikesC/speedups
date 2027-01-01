# Reproducing the comparisons

## Check the archive

Use Python 3.10 or newer with assertions enabled. Run the commands in this directory. All inputs are local synthetic examples. The drivers load trusted project code. A verification should never require running a loop for a quadrillion steps.

```sh
python3 -IBS -bb check_series.py
python3 -IBS -bb schedules/check_clocks.py
python3 -IBS -bb audit.py verify
```

The [first driver](check_series.py) compares the original Python function with the wrapper and the shared engine. On the targeted questions there is a separate specialist implementation for every problem. For each question it tests five seeds, nine sizes through 1,999 and two sizes above a trillion or equal to a quadrillion. A large call must first qualify. Only the shortcut and the specialist run on those large inputs. Small cases also use an independent calculation written alongside each problem. The driver checks that the arguments have not changed.

The [first set of compatibility tests](cases) and [second review](review) cover 500 and 505 calls respectively. They compare result values and types, exception classes and input changes. Some examples deliberately supply invalid calls. They have 137 and 108 exceptions. With the ordinary cutoff in force there are 111 and 113 shortcuts. Repeating with the cutoff temporarily set to zero exercises 128 and 125. The timing runs always use the ordinary cutoff.

The [second driver](schedules/check_clocks.py) checks independently supplied answers and compares the two clock calculations. The [derivation](schedules/DERIVATION.md) explains the equality test and the arithmetic. A few of the smaller examples overlap conceptually. All 370 supplied input tuples are distinct.

The [verifier](audit.py) checks the [candidate source manifest](candidate.sha256), the timing records, job order, application digests, input identities, choices, answers, positive durations and the generated [tables](TABLES.md). The manifest names paths in [the measured version](https://github.com/hugolikesC/speedups/tree/v0.39.0). Use that version for a standalone checksum comparison. In later checkouts the verifier reads [the original single-call engine, planner and wrapper](../release039) with the shared arithmetic. Verification recomputes the reported comparisons from the archive. It cannot establish the past timing of a process from first principles.

## Repeat the timings

Use CPython 3.13 and 3.15, a quiet machine and a fresh output directory. The drivers create files exclusively so that an existing run cannot be overwritten. Put new files in separate folders. Keep measurements from the same machine and configuration together.

```sh
for python in python3.13 python3.15
do
    for pass in 1 2
    do
        "$python" -IBS -bb measure.py --turn "$pass" --dest new/series
        "$python" -IBS -bb schedules/time_clocks.py record --turn "$pass" --dest new/clocks
    done
done
```

For fresh tables in a separate scratch checkout, use the series files in `measurements` and the clock files in `schedules/measurements`. Run `python3 -IBS -bb schedules/time_clocks.py write` before `python3 -IBS -bb audit.py write`. The archived metadata checks expect Apple Silicon macOS and these Python versions. A run on other hardware needs separate metadata and interpretation.

## Timing boundaries

The [main driver](measure.py) compares ordinary Python, [the previous implementation](../release038) and the new reader. A wrapper is created once per sample and called once. No answer or analysis is kept for the next sample.

- After imports the driver prepares the arguments before starting the timer. It times 24 functions from each of three collections at two sizes. It stops before checking the result and inputs. There are 5,184 samples.
- For the targeted collection it also times from just before starting a fresh interpreter to after exit. The child imports the module and any wrapper, reads a JSON array, calculates and prints the answer. The parent verifies the bytes after the timer stops. Empty bytecode directories have writes disabled. Prepared directories were populated using a different seed at size 2,000. There are 3,456 timed launches.
- The [schedule comparison](schedules/time_clocks.py) measures the arithmetic against an unreleased prototype in 1,152 samples. Both calculations use unshifted inputs near a quadrillion positions. The long-cycle group deliberately approaches the prototype’s limit. The other 288 samples build a fresh wrapper and use the first or second large example from each contributor. They include no launch. These are [separate timings](schedules/measurements).

Each comparison uses three shuffled blocks per input. The second pass changes the input and reverses job and method order. The ratios compare sums of per-job medians at a fixed size, interpreter and boundary. The 1.10× rule applies to both passes before rounding. Installation, source generation, preparing inputs or bytecode, encoding and result checks stay off the clocks. File pages can be warm. [Raw main measurements](measurements) include declined examples. The selected interpreter and operating system affect these times.
