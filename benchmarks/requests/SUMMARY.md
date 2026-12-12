# Can yesterday's answer survive an edit?

An order screen needs a total, individual prices and a warning if the bill exceeds a limit. A second screen asks some of the same questions in a different order. A user changes one price while the order is still open. Recalculating everything wastes work. Keeping every old answer risks showing a stale total. When choosing a supplier or a delivery method depends on other answers, even the set of relevant prices can change.

The [nested calculation study](README.md) asks how much a general library can infer from calls made by a normal Python function. It receives input slots, a number of possible questions and the function. Each update supplies an ordinary dictionary of replacements and an ordered tuple of requests. The caller can repeat a request or change values without asking anything. Replies are complete tuples. The engine gets no declared dependency graph and cannot see the next update.

A question may ask lower-numbered questions and read inputs. Its answer must be a plain integer within range, a string, bytes or null. Each active path has at most 24 questions. The function must depend only on these values. If it uses a clock, a global variable or an unreported edit, a reused result can be wrong. The [package guide](../../docs/nested.md) gives the full contract.

## The first result

Six general algorithms competed on ten development streams. We [chose F](CHOICE.md) before opening 24 more. F records reads in a bit mask, propagates the dependencies of children to parents and groups previous answers by their validation time. It can switch to plain per-batch evaluation during periods of heavy change. With each answer it must store enough information to avoid concealing an invalid path through a cached child when depth checking is enabled.

The first [two controls](direct.py) shared computations within each update using a mapping or indexed storage. Every scored pass starts a fresh engine and keeps the answers through engine release. F beat the faster of those two on all 24 test streams in both versions. On CPython 3.13 the sum of complete stream medians fell from 263.795 to 175.463 ms. On 3.15 it fell from 224.033 to 155.344 ms. The selected method ran the calculation 342,138 times instead of 595,081 and returned the same 197,855 answers. The six application designs each contributed two scenarios and two seeds.

## A fairer test of reuse

The direct path inside F also had a faster loop. We wrote [stronger controls](transfer/README.md) using local recursive functions and a simple indexed list. One keeps its entire memo until the first actual change, even across many batches. With the best direct median per stream, the trusted package won 14 of 24 on 3.13 and 15 of 24 on 3.15. It took 178.936 ms against 232.658 on 3.13. Checking every argument, result and dependency path in Python raised that time to 468.380 ms.

Eleven further applications supplied a specialist implementation each. Across their 22 [new streams](transfer/RESULTS.md), the trusted package won 11 against general direct evaluation on 3.13 and 12 on 3.15. The checked mode won only four on each version. Specialists won every stream against both modes. A separate report over published source history also favored a custom incremental calculation. Application knowledge can remove the need to ask these questions at all.

## Remembering more

The [history analysis](history/RESULTS.md) found 68,792 additional avoidable calculations by keeping older paths instead of only the last one. That required 132,131 extra probes of inputs and child answers. Work counts cannot tell us whether this trade will pay for itself.

The [native follow-up](native/SUMMARY.md) speeds up the checked path. It measures a simpler C control too, so that the cost of checking a callback is easier to distinguish from the benefit of skipping one. All timings here come from one computer. Compare with the simplest correct calculation for your own input sequence.
