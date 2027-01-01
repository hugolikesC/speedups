# FirstStep 0.3.0 can keep going after a pattern breaks

Changing one byte used to erase the entire benefit of a long repeated sequence. The new scanner found useful stretches on both sides of that change in all twelve programs. On eight previously unseen kinds of data, the first import and answer beat the released 0.2.0 module twice in **88 of 96 Mac comparisons and 89 of 96 in Debian**. Every job stayed in the results, including a group where the new scanner cost time.

[Which gains survived all four comparisons?](OVERLAP.md) · [Download and examples](USAGE.md) · [Short account](SUMMARY.md) · [Mac tables](TABLES.md) · [Debian tables](linux/TABLES.md) · [How it works](README.md)

## What a first answer costs

The engine receives source, an ordinary million-byte string and a scalar. It gets no boundaries, repeat length or earlier result. The clock starts before importing the extension into a fresh interpreter. It includes source analysis, finding and checking repetitions, any compilation, evaluation and returning the result. Python code and input bytes are ready. The separate process clock includes program launch, reads, output collection and exit. Building software, installation and cold filesystem startup are outside the claim.

The table divides each comparison time by 0.3.0 time. A number above one favors 0.3.0. The pair of numbers in each cell gives the two passes. Wins count a strict improvement on the same program and type of input in **both** passes. All rows use the same 96 jobs. Each total sums job medians from three shuffled observations per method.

| Measurement | Mac ratios | Mac wins | Debian ratios | Debian wins |
| --- | ---: | ---: | ---: | ---: |
| Import and first answer against 0.2.0 | 1.97× / 1.85× | 88 | 2.98× / 2.77× | 89 |
| Import and first answer against one region | 1.96× / 1.84× | 88 | 3.00× / 2.79× | 90 |
| Import and first answer against literal Python | 29.86× / 27.68× | 96 | 88.01× / 82.16× | 96 |
| Import and first answer against better ready Python | 15.92× / 14.91× | 85 | 42.22× / 39.95× | 90 |
| Standalone command against the 0.2.0 command | 1.09× / 1.15× | 73 | 2.27× / 2.16× | 90 |
| Standalone command against better Python process | 4.68× / 4.87× | 95 | 31.74× / 30.82× | 96 |
| Standalone command against dedicated checked C | 0.88× / 0.92× | 7 | 1.75× / 1.66× | 81 |
| Standalone command against dedicated unchecked C | 0.94× / 0.93× | 12 | 1.40× / 1.35× | 73 |

The first import and answer took 1.45 and 1.54 ms per job on the Mac, down from 2.85 ms on each pass in 0.2.0. On Debian the corresponding figures were 0.63 and 0.65 ms, down from 1.87 and 1.80 ms. The time to start a whole interpreter can be much larger. Running a whole Python process with 0.3.0 in place of 0.2.0 improved the Mac total by only 1.04× and 1.02×. A dedicated C program beat the new standalone command in the Mac aggregate. The same two C comparisons favored the new command in Debian.

## What the tests decided

The [rules set before opening the inputs](PLAN.md) required two first-answer ratios above 1.25 and at least 60 repeat wins spread across inputs and functions. Both environments passed against [0.2.0](../segments/RESULTS.md) and against the [one-region prototype](../motifs/RESULTS.md). On the Mac, seven inputs each contributed at least eight repeat wins, and every program won on five or more inputs.

For the more ambitious tenfold test, we used the quicker median of the literal loop and its alternative Python implementation for each job. The Mac totals beat tenfold on both passes. Only 60 of 96 individual comparisons did so twice, short of the declared 64. Debian passed with 73 of 96, spanning all eight input types and ten programs. The time for the call alone, excluding import, improved by 3.27× and 2.88× on the Mac and 3.89× and 3.44× on Debian against the one-region prototype. Those diagnostic ratios cannot stand in for first-use results.

## Why checking every byte can still work

A million identical instructions are sometimes more expensive than a million byte comparisons. The engine finds candidate regions in the expanded data. It compares exact slices to confirm each repetition, then checks the program separately. A verified recurrence of the full state allows whole cycles to be skipped. A polynomial proposal requires proving every update and arithmetic check over the proposed interval. An unusual reading, partial copy or unproved tail still runs from the exact state already reached.

The [input generator](panel.py) covers room sensors, patterned cloth, a display, a reference waveform, signal timing, test charts, a plotter and a cable test. The first four include small disruptions. The others change the repeating pattern. No caller tells the engine which case it has.

| Primary work per environment | Pass 1 | Pass 2 |
| --- | ---: | ---: |
| Bytes supplied | 96,000,000 | 96,000,000 |
| Ordinary rule applications skipped | 95,260,381 | 94,570,171 |
| Ordinary rule applications retained | 739,619 | 1,429,829 |
| Successful region advances | 550 | 545 |
| Jobs with at least two advances | 96 | 96 |
| Jobs needing a compiled remainder | 1 | 3 |

Skipped applications count work in the original program. They do not count the cost of discovery, exploratory calculation or proof. All those costs are present in the clock.

## Where time was lost

The [independent disturbance check](DISTURBANCES.md) revisits the strongest pair after timing. On both input turns it retained over 98% skipped updates after 28 additional changes and lost all region skips at 40. Those are work counts. Timing depends on the cost of the checks. A [separate 96-region experiment](CAPACITY.md) recovered skips at 40 changes.

- **Long patterns.** P6 changes between striped images and a 911-byte gradient. At 0.904× and 0.905× against 0.2.0, the Mac took about 11% longer in total despite seven individual repeat wins. The worst individual Mac loss to that release was 2.25× on [N10](../motifs/unseen/n10.py) on the first chart. Discovering a repetition alone does not mean that proving it is cheap.
- **Random data.** The uniform development input had zero region advances. The Mac ratios against 0.2.0 were 0.995× and 1.014×. Debian gave 1.001× and 0.986×. Neither environment triggered the declared uniform cost warning against either earlier version.
- **A single change.** Both turns changed one byte in the old repeat at an interior position. All twelve jobs beat the previous single-region implementation twice. The Mac total ratios were 2.86× and 2.75× and the Debian ratios were 7.10× and 6.42×. These are separate development checks.
- **A different question.** Twelve known functions share each of eight new constructed inputs. These comparisons measure transfer to new inputs that contain recurring structure. They do not establish performance on new programs, everyday files or a population of independent workloads.

## Evidence and reproduction

The [frozen engine and plan](https://github.com/hugolikesC/speedups/commit/bc5865d28f92af0f41e54bcdfbdf3fc75571db30) preceded [opening the eight generators](https://github.com/hugolikesC/speedups/commit/8ecc1f9828375af79bfd3bfb8da5e7ed924e41eb). The test uses macOS ARM64 and Debian 13 ARM64 in a VM on that same physical processor. Their Python versions, loaders and other software differ. The two environments give 15,840 timed observations in all, including 36 development jobs per pass. They agreed on the input bytes, programs, schedules, answers, route selections and work counts for all 264 matched cases.

- [Mac records](measurements) and [hashes](measurements.sha256)
- [Linux records](linux/measurements) and [hashes](linux/measurements.sha256)
- [All ten methods](trial.py), [input checks](check.py) and [table reconstruction](audit.py)

From this directory run the following with a full checkout and CPython 3.10 or newer.

~~~sh
python3 -IBS -bb audit.py tables --linux
python3 -IBS -bb audit.py verify --linux
~~~

The second command also evaluates both trusted reference functions for each job. Add `--extension local` after following the [build instructions](README.md) to replay module answers and diagnostics. The release packages use the exact module and command digests in the two timing files for each system. For a new build whose binary hashes differ, review the [trial code](trial.py) before running a separate study.
