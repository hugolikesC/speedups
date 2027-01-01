# Can an ordinary sum match a specialist command on its first run?

[Plan](../WHOLE.md) · [Earlier operations](EARLIER.md) · [Guide](RELEASE.md) · [All groups, losses and totals](TABLES.md) · [Timing records](measurements) · [Component selection](../RESULTS.md)

Packet 1.3 accepts a sum over a range or a grid, with integer parameters. It chooses a calculation from the expression in the request. We compared it with a Python loop, the existing Python formula reader, and tailored code in Python and Go. We used 24 new planning questions, six each for price changes, rounded pack counts, comparisons between schedules and feasible grid points. These questions were designed to fit the language.

## From launch through exit

For each group, divide the sum of control medians by the sum for Packet across 24 jobs. The ranges cover two passes with different input seeds, each run with CPython 3.13.18 and 3.15.3. A ratio above one favors Packet.

| Input size | Python loop | Python formula | Tailored Python | Tailored Go |
| --- | ---: | ---: | ---: | ---: |
| 8 terms or 3 × 4 | 3.99–4.69× | 4.05–4.74× | 4.17–4.75× | 1.01–1.09× |
| 200,000 terms or 640 × 480 | 5.90–6.86× | 4.27–4.66× | 4.16–4.59× | 1.03–1.08× |
| 1,000,000 terms or 1,600 × 1,200 | 11.88–16.80× | 3.46–4.55× | 3.50–4.64× | 0.92–1.11× |

The Python programs read prepared bytecode in fresh interpreters. All programs open the same local JSON file and print a decimal integer. Only the two general formula programs need to interpret the expression. Each specialized program already knows the question. The compiled control receives its identifier on the command line. The time includes reading the input, collecting standard output and waiting for exit.

We required 1.10× in both passes of an environment for a gain. Packet cleared that threshold against all three Python comparisons at every size. It never cleared it against tailored Go. The in-memory results point to interpreter startup and imports as an important part of the launch difference on tiny requests. Do not expect the same difference inside an application that is already running.

## In an existing process

When the formula and arguments are available in memory, Packet's calculation starts with the expression string and parameter map. Timers are inside each language process. Checks and transport between the runner and compiled code happen outside the clock. The [tailored Python](../specialists) and [tailored Go](../compiled) implementations go straight to the calculation. A plain Python loop can also finish sooner on a small problem.

At the largest size, the plain Python loops took 7,524× to 10,549× as long in total and the Python formula reader took 5.17× to 6.89× as long. Tailored Python took 37% to 46% of the general compiled time. Tailored Go took 5% to 10%. For repeated work with predictable questions, a few short functions still have an advantage. The large loop ratio is specific to visiting every position when the formula can skip most of them.

## Earlier commands

We reran both executables against the same 192 files from the [previous release](../../../first-command/expanded/RESULTS.md), checking request and answer fingerprints first. They include 48 earlier single or mixed requests, 72 grids and 72 paired schedules. The rebuilt 1.2 executable matched the published bytes. The new executable was 3,031,090 bytes, up 49,680 bytes or about 1.7%.

Packet 1.3 took 3.8% to 5.2% less time in total in the six group and pass comparisons. These differences are below the 10% target. There were 55 individual losses out of 384 comparisons. The worst ratio was 0.736× on a 32-request packet. No group crossed the 5% slowdown threshold for a further test.

## Verification and limits

The [independent checks](verify.py) matched 3,220 complete formulas to exact references, including 1,545 checked point by point. The [control checks](validate.py) tested 864 compiled answers. Each of 996 invalid requests was placed after a valid one and the program had to exit with an error without returning that earlier answer. The [examples](examples.py) cover mixed commands, a full 128 lines, files, pipes and line endings.

Across the 24 questions there were 4,320 launches and 4,320 calls in memory. We used three shuffled blocks per job. The second pass reversed the order of jobs and methods. The earlier inputs added 3,840 launches, with five blocks per job and two passes. Every observed answer matched. Measurements were made on one Apple Silicon Mac with Go 1.27.5 and one Go execution thread. The operating system could retain file pages. The measurements exclude installing, generating data, verifying outputs and waiting for work to arrive.

## Reproduce

From this folder, use the release checkout, Go 1.23 or later, and Python 3.10 or later. The audit checks the saved evidence without retiming. To collect separate runs, place them in new directories.

~~~sh
python3 -IBS -bb audit.py verify
python3 -IBS -bb build.py out
python3 -IBS -bb verify.py out/speedups-packet
python3 -IBS -bb validate.py out
python3 -IBS -bb examples.py out/speedups-packet
export GOMAXPROCS=1
for pass in 1 2; do
  for py in python3.13 python3.15; do
    "$py" -IBS -bb launch.py out --turn "$pass" --dest new-times
  done
done
for kind in legacy grid paired; do
  python3 -IBS -bb earlier.py "$kind" out new-times
done
~~~
