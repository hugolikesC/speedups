# Verified skips help selected step functions

**The broad tenfold test failed.** With a million ticks and a fresh, empty bytecode directory the engine was 1.139–1.150× as fast as the ordinary loop across the 24 jobs. The independent solutions cost only 66.8–68.2% of the engine's time. Seven programs beat the ordinary loop on all four passes. Zero beat the better control on all four.

[Short report](SUMMARY.md) · [Decision made in advance](PLAN.md) · [Proof and example](PROOF.md) · [All tables](TABLES.md) · [Raw times](measurements)

| CPython and seed | Ordinary | Independent | Engine | Ordinary / engine | Better / engine |
| --- | ---: | ---: | ---: | ---: | ---: |
| 3.13.18 first | 271.27 ms | 157.72 ms | 236.02 ms | 1.149 | 0.668 |
| 3.15.3 first | 252.32 ms | 148.84 ms | 219.32 ms | 1.150 | 0.679 |
| 3.15.3 second | 248.30 ms | 148.67 ms | 218.08 ms | 1.139 | 0.682 |
| 3.13.18 second | 272.56 ms | 160.83 ms | 239.30 ms | 1.139 | 0.672 |

Each time is the average of 24 medians. The better control takes the smaller Python median for each job. At this size the independent implementation won that comparison on every job. Even the worst individual loss counts. In the fourth pass, the engine cost 3.58 times as much as the better solution on [C5](programs/c5.py).

At eight ticks, the faster control cost 91–92% of the engine time. At 4,096 it cost 84–85%. Importing the engine can already cost more than the calculation. A populated bytecode directory did not overturn the million-tick conclusion. The [next experiment](first-process/PLAN.md) lets Python read its installed standard library cache and requires each method to process the program file anew.

## Reproduce

The repository contains the original [candidate manifest](candidate.sha256) and [program manifest](programs.sha256). Use trusted files and keep assertions enabled. From this directory, run the following commands using CPython 3.13 or 3.15.

~~~sh
python3 -IBS -bb check.py
python3 -IBS -bb audit.py verify
~~~

The audit regenerates all 144 combinations of input, program and size, checks their independent and engine answers, reconstructs all four schedules and compares the generated tables and [measurement hashes](measurements.sha256). Use `audit.py tables` for a faster structural check without recomputing the answers. To collect new samples, use `measure.py record --turn 1 --dest scratch` and repeat with `--turn 2` on both interpreters. The recorder refuses to replace existing samples. File pages can be warm and scheduling can vary. Four passes on one shared Apple Silicon Mac are not a hardware survey.
