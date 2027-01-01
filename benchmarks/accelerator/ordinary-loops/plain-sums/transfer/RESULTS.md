# What happened when contributors could choose the algorithm?

**Zero of the 24 main programs used a shortcut.** At size 100,000 the plain functions took 97.7–99.4% of the time of the wrapper with imports ready. When starting a process with an empty bytecode directory, the wrapper added 7.7–8.4 milliseconds per job on average. The time saved on [matched distant sums](../RESULTS.md) did not carry over to this mix of work.

[Questions and plan](PLAN.md) · [Shared brief](BRIEF.md) · [Short account](SUMMARY.md) · [Timing tables](TABLES.md) · [All programs](applications) · [Method choices for both versions of each calculation](REPRESENTATION.md)

## What was fixed in advance

The [published comparison](https://github.com/hugolikesC/speedups/tree/a2cbbda827a5a9eb49a2fe8f74ab8ca0ebf8775b/benchmarks/accelerator/ordinary-loops/plain-sums/transfer) specifies 24 questions, the comparison rule and the input sizes. The [engine checksums](../candidate.sha256) were fixed before the questions were distributed. Each AI contributor received one question and a shared brief, with a free choice of algorithm. The [24 submitted programs](https://github.com/hugolikesC/speedups/tree/858eafe3c22797154b750a8d8bd4ae2550e97d5b/benchmarks/accelerator/ordinary-loops/plain-sums/transfer/applications) were retained as submitted.

Contributors had worked on related experiments. We deliberately included four questions about higher powers or distant coordinates and selected the remaining topics ourselves. This is an AI-assisted synthetic comparison. Its coverage is specific to these solutions. It gives no estimate of how often a shortcut would apply in a random repository.

## Where did the loops go?

| Problem | Choice made in the main solution |
| --- | --- |
| [Square image buffers](applications/D/workload.py) | Subtract two sums of squares evaluated at the endpoints. |
| [Cubed timing errors](applications/AE/workload.py) | Subtract the squares of two triangular numbers. |
| [Ordered lineups](applications/BP/workload.py) | Sum the choices of four players by cancelling successive binomial coefficients, then multiply by 24. |
| [Products of coordinates](applications/CJ/workload.py) | Multiply the sum of the row addresses by the sum of the column addresses. |

There was no element-by-element loop left in any of these four main solutions. Other tasks called for [merging sorted intervals](applications/AN/workload.py), [following a route to its first repeated station](applications/CI/workload.py) or [counting changes with a library function](applications/CO/workload.py). They kept those algorithms. A requirement that every contributor write an explicit range would have changed the question.

A separate [exploratory check](contrast.py) asked whether the alternative implementations supplied for checking answers would expose a supported loop. At sizes 1,000 and 100,000 on both seeds, the engine chose `counters` for the [garden-bed checker](applications/AM/workload.py) and `grid` for the [distance checker](applications/BD/workload.py). It ran neither main solution by these methods. The other 22 checkers received no shortcut. We validated both forms at 1,000. At 100,000 this extra comparison asks only for the method, with no time or answer attributed to the checker. The [full list](REPRESENTATION.md) is separate from the timed results.

## How much did the attempt cost?

All figures come from the same Apple Silicon Mac. Each range covers two passes on each of CPython 3.13.18 and 3.15.3. Time is the average of the 24 per-task medians. Each ratio divides the corresponding sums within one pass. Values above one favour 0.42.

| Boundary | Size | Plain | 0.42 | Plain / 0.42 | 0.41 / 0.42 |
| --- | ---: | ---: | ---: | ---: | ---: |
| In memory | 8 | 0.57–0.62 µs | 8.85–9.43 µs | 0.061–0.070× | 0.982–1.017× |
| In memory | 100,000 | 2.02–2.16 ms | 2.05–2.17 ms | 0.977–0.994× | 0.985–0.999× |
| Launch with empty bytecode | 100,000 | 101.91–107.16 ms | 109.66–114.94 ms | 0.925–0.932× | 0.996–1.008× |
| Launch with prepared bytecode | 100,000 | 52.32–53.38 ms | 54.30–55.64 ms | 0.950–0.981× | 0.994–1.013× |

The predeclared rule requires a ratio strictly above 1.10 on both passes of a given interpreter, boundary and size. Against plain Python and 0.41, no row qualifies. Small differences may reflect noise. Every method took the same program as input and returned the same integer.

At size eight, 0.39 took 2.25–4.47 times as long in aggregate as 0.42. That result is unusually sensitive to one program. After seeing it we recomputed each pass 24 times, leaving out one program at a time. Omitting the [route task](applications/CI/workload.py) gave the lowest remaining ratio each time, **0.984–1.006×**. Its median fell from 268–794 µs in 0.39 to 2.5–4.6 µs in 0.42, while the plain call still took less than one microsecond. The [small-call change](../../small-calls/RESULTS.md) in 0.40 was already present in 0.41. Our [tables](TABLES.md) keep the original comparison, the largest individual losses and the sensitivity calculation.

## Record and replay

In memory, inputs and imports were ready. Each wrapper attempt constructs a new `Accelerator` and includes its first call through the returned answer. Each fresh process includes startup, imports, input decoding, answer printing and exit. The prepared directory was populated using other arguments. Operating system file pages may be cached. Timing excludes installation, preparing bytecode, generating and encoding arguments and checking the answer.

The [driver](varied.py) records three observations per method and job in shuffled blocks. Pass two changes the argument seed and reverses both job and method order. The [records](measurements) cover 2,304 calls and 2,304 launches. There are 480 small examples, including empty inputs, with a separate answer calculation on CPython 3.10 through 3.15. For the measured large inputs the program's direct answer is the reference. The large reference is not an independent proof of the underlying algorithm.

In a trusted checkout, run these commands in this directory. The first two verify the records and the separate method comparison. Use [the parent audit](../audit.py) to check all studies and the engine checksums together. The optional measurement loop writes to a new directory.

```sh
python3.13 -IBS -bb varied_audit.py verify
python3.13 -IBS -bb contrast.py verify
out=$(mktemp -d)
for turn in 1 2
do
    python3.13 -IBS -bb varied.py --turn "$turn" --dest "$out"
    python3.15 -IBS -bb varied.py --turn "$turn" --dest "$out"
done
```
