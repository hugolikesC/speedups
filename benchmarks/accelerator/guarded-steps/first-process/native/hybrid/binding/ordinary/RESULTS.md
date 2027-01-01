# A first answer from an ordinary range loop

**On twelve previously unseen million-iteration jobs, the translator beat the original Python command on all twelve twice.** From launch through exit, the originals took 2.78× and 2.98× as long in total. The [primary target](PLAN.md) required more than twice the speed on each pass, with nine individual wins twice. Against the stronger comparison, which allowed a different algorithm on every file, five of the twelve won twice. The broad tenfold goal failed.

[Try it](README.md) · [4,000-character account](SUMMARY.md) · [Raw times](measurements) · [All comparisons](TABLES.md) · [Translator](instant_loop.py) · [Reproducible test](audit.py)

## What the times include

The command reads a trusted Python file with one ordinary integer loop. The user supplies the function name and integer arguments. It builds the [state rule](../../README.md) on demand. We introduced no special code for any of the tests. The [candidate](https://github.com/hugolikesC/speedups/commit/f1b0e92f) and decision rule were fixed before inspecting the [twelve files](https://github.com/hugolikesC/speedups/commit/90ae9517) prepared by a separate AI contributor. All twelve worked on both inputs at both sizes. They were written for this language and are synthetic.

The following times are milliseconds per million-iteration job, averaged over per-job medians of three observations each. Both forms of the translator use the same prebuilt native engine. Source reads the generic translator from Python source. Installed also has checked hash bytecode for that generic translator. Neither path has seen this application before.

| Clock | Plain loop | Better Python | Source | Installed | Plain / source, by pass |
| --- | ---: | ---: | ---: | ---: | --- |
| New command including exit | 158.61–165.63 | 124.03–126.91 | 55.54–57.03 | 50.89–53.07 | 2.78×, 2.98× |
| First use including imports | 115.78–121.56 | 81.91–83.73 | 9.88–10.75 | 7.26–8.28 | 10.77×, 12.31× |
| First use after imports | 115.78–121.56 | 81.91–83.73 | 4.98–6.09 | 5.30–6.36 | 19.00×, 24.40× |

The two inner clocks both include parsing the original function, translating it, executing or proving the loop and returning the first result. The ordinary Python and specialist functions start ready on those clocks. Better Python means the smaller median for each job and clock. Against that baseline, the source translator was 2.17–2.28× faster from launch and 7.62–8.48× faster inside Python including imports, by aggregate time. Installing generic bytecode gave 9.89–11.53× on that second clock. It still won only five individual files twice.

## Why wins differ

All five repeated wins against the stronger in-process comparison came from jobs on which the engine skipped **zero** iterations. The [meetings](applications/g2.py), [puzzle](applications/g6.py), [walk](applications/g7.py), [delivery estimate](applications/g9.py) and [trading interval](applications/g11.py) benefit from native code. All five individually exceeded tenfold on both first-use passes against the better ready control. Large gains on expensive tasks dominate an aggregate comparison.

Conversely, the [video filter](applications/g3.py) skipped 999,926 iterations on pass two. A formula for the number of neighboring frames can solve the entire problem in a few operations. On pass one the translator skipped no iterations and took over 5,200× as long as that ready control including translator imports. The [pixel rounding](applications/g4.py) example skipped 999,840 iterations on both passes and also lost to its formula.

At eight iterations all twelve favored the better Python command over source on both passes. In an existing interpreter, the better ready function averaged 4.67–4.70 microseconds. A first request including imports took 4.92–5.00 milliseconds with the source translator and 2.24–2.27 milliseconds with generic bytecode. Keep the ordinary call for small inputs.

## Scope and checks

One Apple Silicon Mac ran CPython 3.15.3. Each of the 576 launches computed one answer. The OS may retain files across processes. Installing dependencies and building the engine were outside timing. The [test suite](test.py) matched 333 ordinary results and rejected 37 invalid or unsupported requests on each of CPython 3.10 through 3.15. Only the trusted integer subset in the [input contract](README.md) is covered. Use the [replay instructions](README.md#test-and-repeat) to check the recorded results.
