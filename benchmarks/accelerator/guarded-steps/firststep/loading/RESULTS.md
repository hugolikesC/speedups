# Faster imports made this mix slower

**Keep the complete 0.3.0 module as the default.** With the compiler deferred, 149 of 226 jobs returned a first answer faster on both passes. Even so, total first-answer time increased by 4.5% and 4.8%. Most requests saved less time than the cost of handling a few dozen retries.

[Experiment](README.md) · [Short account](SUMMARY.md) · [Complete tables](TABLES.md) · [Raw observations](measurements)

## What changed

The [full release](../patchwork/USAGE.md) loads one native module weighing 2,920,160 bytes. A smaller build weighs 569,056 bytes and keeps the same parser, interpreter, arithmetic checks and proofs. The compiler is reachable through a second file. The experiment uses the entire original engine for that file, verified byte for byte. Total storage therefore grows to 3,489,216 bytes. This isolates a practical way to defer loading. It cannot measure the limit of an implementation that moves only the compiler out of the module.

When the small engine refuses a calculation, the [bridge](defer.h) loads the complete sibling and retries the request from the beginning. This incurs extra loading, parsing and sometimes repeated work. An out-of-band check attempts each request with the companion absent to see which ones need it. Every timed request has access to the full implementation. Every result and diagnostic matched the earlier comparison.

## Measured effects

Each column gives the complete engine time divided by the deferred engine time. Above one favors deferral. The first-answer rows include import and all work to produce a value. Time starts in a fresh interpreter with the input, source and module path ready. Each job uses a median of three paired observations per method and pass. Totals sum those medians. Both counts the same jobs winning on the two turns.

| Comparison | Jobs | Pass 1 | Pass 2 | Both |
| --- | ---: | ---: | ---: | ---: |
| Import only | 226 | 1.189× | 1.187× | 209 |
| First call after import | 226 | 0.872× | 0.872× | 103 |
| Import plus first call | 226 | 0.957× | 0.954× | 149 |
| Launch through process exit | 226 | 0.992× | 1.000× | 54 |
| First answer on the earlier mix | 94 | 0.923× | 0.926× | 40 |
| First answer on changing data | 132 | 1.026× | 1.007× | 109 |
| First answer when small alone sufficed twice | 163 | 1.131× | 1.118× | 149 |
| First answer when both turns needed a retry | 60 | 0.881× | 0.888× | 0 |

Three other jobs needed the companion on only one turn. The 163 and 60 are groups identified by the diagnostic after choosing the method. They are not a prediction rule a caller can use for free. The full comparison retains all 226.

The first-pass import dropped from 0.873 to 0.735 ms per job. The call after import grew from 1.727 to 1.981 ms. A typical smaller win on the 163 jobs could not compensate for the roughly 0.83 ms average penalty on the 60 repeat retries. No job doubled its first-answer speed on both turns. Both the first-answer and process criteria in the [plan](PLAN.md) missed.

## Checks and scope

The [fixed experiment](https://github.com/hugolikesC/speedups/commit/445186a9f4d2a2161114bc13c57611d1235805a2) reuses all jobs in the [mixed study](../segments/RESULTS.md) and the [changing data study](../patchwork/RESULTS.md). The jobs, including all controls, are known synthetic examples. These 2,712 observations used CPython 3.15.3 on one ARM64 Mac with filesystem caches potentially warm. The [audit](audit.py) checks every schedule, reference, clock and source fingerprint. With both measured builds it can repeat the three-way test of full, split and isolated modules. The [guide](README.md) includes the commands.

The six Mac CPython versions from 3.10 to 3.15 also passed the short interface checks, including erroneous inputs. This is a research variant. The published FirstStep wheel still has one module. The evidence favors reducing repeated work before considering any change to that package.
