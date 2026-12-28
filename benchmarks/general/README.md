# General software optimization experiments

This collection asks which shortcuts survive a change of application. The [measurement plan](PLAN.md) fixes how to compare each proposal with a direct method and a stronger alternative. The [driver](trial.py) checks exact output order, values and types. A proposal can lose. The letters identify the original submissions throughout the study.

Each row can have three separate artifacts. **Idea** explains the mechanism and the first work counts. **Program** contains three applications and an adverse example using the same shortcut. **Report** explains the assumptions and tradeoffs. An em dash marks work still awaiting checks. None of these links by itself establishes an elapsed-time gain.

Programs use plain immutable inputs. They receive one full job and must construct and maintain their own state. Each submission has its own small demonstration. Run the checks in a trusted checkout, for example with the following commands from this directory, replacing the letter as needed.

~~~sh
python3 -B ideas/CE/experiment.py
python3 -B programs/CE/check.py
python3 -I -B -S -bb trial.py --check CE
~~~

## Short jobs

| ID | Focus | Idea | Program | Report |
|---|---|---|---|---|
| A | Input dependencies | [Use the last answer to check only the writes](ideas/A/idea.md) | — | — |
| B | Shared work | [One computation for several ordered requests](ideas/B/idea.md) | — | — |
| C | Repeated actions | [Jump through a recurring schedule while totals keep changing](ideas/C/idea.md) | — | — |
| D | Queued requests | [Sharing work across a short queue of changing ranges](ideas/D/idea.md) | — | — |
| E | Demand-driven evaluation | [Run only the work that can affect the requested result](ideas/E/idea.md) | — | — |
| F | Index admission | [Build an index only where two searches overlap](ideas/F/idea.md) | — | — |
| G | Bounded caches | — | — | — |
| H | Memory layout | [Compact packed rows in one call](ideas/H/idea.md) | — | — |
| I | Ordering | [Try the check that failed near the last edit](ideas/I/idea.md) | — | — |
| J | Certificates | — | — | — |
| K | Immutable snapshots | [Reuse one batch of immutable work](ideas/K/idea.md) | — | — |

## Rare edits

| ID | Focus | Idea | Program | Report |
|---|---|---|---|---|
| L | Input dependencies | [Wake a pipeline only when an observed decision can change](ideas/L/idea.md) | — | — |
| M | Shared work | [Reuse whole sections of a changing pipeline](ideas/M/idea.md) | — | — |
| N | Repeated actions | [Jumping across changing states in integer pipelines](ideas/N/idea.md) | — | — |
| O | Queued requests | — | — | — |
| P | Demand-driven evaluation | [Proving a report survives a changed input](ideas/P/idea.md) | — | — |
| Q | Index admission | — | — | — |
| R | Bounded caches | — | — | — |
| S | Memory layout | — | — | — |
| T | Ordering | [Group rows by the check that previously rejected them](ideas/T/idea.md) | [Program](programs/T/README.md) | — |
| U | Certificates | [One interval can clear a whole source fan-out](ideas/U/idea.md) | [Program](programs/U/README.md) | — |
| V | Immutable snapshots | [Share pipeline results and index only the layers an edit reaches](ideas/V/idea.md) | [Program](programs/V/README.md) | — |

## Large key spaces

| ID | Focus | Idea | Program | Report |
|---|---|---|---|---|
| W | Input dependencies | [Invalidate a few live results with two byte lookups per write](ideas/W/idea.md) | — | — |
| X | Shared work | [Reuse the cells a computation actually read](ideas/X/idea.md) | [Program](programs/X/README.md) | — |
| Y | Repeated actions | [Jumping silent runs for a few active keys](ideas/Y/idea.md) | [Program](programs/Y/README.md) | — |
| Z | Queued requests | [Coalesce queued reads between assignments](ideas/Z/idea.md) | [Program](programs/Z/README.md) | — |
| AA | Demand-driven evaluation | [Skip history by proving the state at a replay boundary](ideas/AA/idea.md) | [Program](programs/AA/README.md) | — |
| AB | Index admission | [Buy only the missing positions on a repeat](ideas/AB/idea.md) | [Program](programs/AB/README.md) | — |
| AC | Bounded caches | [Delay the key copy until a byte range looks reusable](ideas/AC/idea.md) | [Program](programs/AC/README.md) | — |
| AD | Memory layout | [Screen packed records with one temporary byte column](ideas/AD/idea.md) | — | — |
| AE | Ordering | [Predict a rejection by its distance from either end](ideas/AE/idea.md) | [Program](programs/AE/README.md) | — |
| AF | Certificates | [Reusing rejection decisions across different branches](ideas/AF/idea.md) | — | — |
| AG | Immutable snapshots | [Reuse the last result by checking the reads that produced it](ideas/AG/idea.md) | [Program](programs/AG/README.md) | — |

## Changing phases

| ID | Focus | Idea | Program | Report |
|---|---|---|---|---|
| AH | Input dependencies | [Reuse a result under a budget for watching reads](ideas/AH/idea.md) | — | — |
| AI | Shared work | [Reuse a pure stage and watch one key during a pause](ideas/AI/idea.md) | [Program](programs/AI/README.md) | — |
| AJ | Repeated actions | [Replaying an observed loop with a budget for false matches](ideas/AJ/idea.md) | [Program](programs/AJ/README.md) | — |
| AK | Queued requests | [Share overlapping range folds without dropping queued replies](ideas/AK/idea.md) | [Program](programs/AK/README.md) | — |
| AL | Demand-driven evaluation | [Stable minimum with a budget for failed bounds](ideas/AL/idea.md) | [Program](programs/AL/README.md) | — |
| AM | Index admission | [One index, one challenger, one signed balance](ideas/AM/idea.md) | [Program](programs/AM/README.md) | — |
| AN | Bounded caches | [Memoization with a budget for failed comparisons](ideas/AN/idea.md) | [Program](programs/AN/README.md) | — |
| AO | Memory layout | [Packed record expansion with bounded page reuse](ideas/AO/idea.md) | [Program](programs/AO/README.md) | — |
| AP | Ordering | [Predict one failing check and pay for mistakes from observed work](ideas/AP/idea.md) | — | — |
| AQ | Certificates | [Reusing ordered results between observed endpoints](ideas/AQ/idea.md) | — | — |
| AR | Immutable snapshots | [Reusing immutable results across changing jobs](ideas/AR/idea.md) | [Program](programs/AR/README.md) | — |

## Many consumers

| ID | Focus | Idea | Program | Report |
|---|---|---|---|---|
| AS | Input dependencies | [Validating ranges of cached answers from recent writes](ideas/AS/idea.md) | — | — |
| AT | Shared work | [Share checkpoints across differently sized views](ideas/AT/idea.md) | [Program](programs/AT/README.md) | — |
| AU | Repeated actions | [Shared jumps through a repeating input](ideas/AU/idea.md) | — | — |
| AV | Queued requests | [Sharing prefix folds across edits and unequal reads](ideas/AV/idea.md) | [Program](programs/AV/README.md) | — |
| AW | Demand-driven evaluation | [One ordered scan for many different limits](ideas/AW/idea.md) | [Program](programs/AW/README.md) | — |
| AX | Index admission | [One index budget for everyone reading a snapshot](ideas/AX/idea.md) | [Program](programs/AX/README.md) | — |
| AY | Bounded caches | [Share the computation behind several reply lengths](ideas/AY/idea.md) | [Program](programs/AY/README.md) | — |
| AZ | Memory layout | [Expand overlapping requests into one shared byte buffer](ideas/AZ/idea.md) | [Program](programs/AZ/README.md) | — |
| BA | Ordering | [Reusing a failed check across many consumers](ideas/BA/idea.md) | [Program](programs/BA/README.md) | — |
| BB | Certificates | [One certificate for many consumers of a branch decision](ideas/BB/idea.md) | [Program](programs/BB/README.md) | — |
| BC | Immutable snapshots | [Sharing prefix results across readers and edits](ideas/BC/idea.md) | [Program](programs/BC/README.md) | — |

## Order and offsets

| ID | Focus | Idea | Program | Report |
|---|---|---|---|---|
| BD | Input dependencies | [Reusing ordered queries across splices](ideas/BD/idea.md) | [Program](programs/BD/README.md) | — |
| BE | Shared work | [Replaying ordered work after edits](ideas/BE/idea.md) | — | — |
| BF | Repeated actions | [Jumping over unchanged actions after a splice](ideas/BF/idea.md) | — | — |
| BG | Queued requests | [Sharing ordered replays across queued edits](ideas/BG/idea.md) | — | — |
| BH | Demand-driven evaluation | [Skip unobservable work in ordered updates](ideas/BH/idea.md) | [Program](programs/BH/README.md) | — |
| BI | Index admission | [When to index an ordered range](ideas/BI/idea.md) | — | — |
| BJ | Bounded caches | [Reuse ordered work across edits without copying cache keys](ideas/BJ/idea.md) | [Program](programs/BJ/README.md) | — |
| BK | Memory layout | [Use a packed scan result as its own edit checkpoints](ideas/BK/idea.md) | — | — |
| BL | Ordering | [Recheck a failed condition once for several ordered rules](ideas/BL/idea.md) | [Program](programs/BL/README.md) | — |
| BM | Certificates | [Reusing an ordered scan across edits and threshold changes](ideas/BM/idea.md) | [Program](programs/BM/README.md) | — |
| BN | Immutable snapshots | [Reusing an ordered scan after a splice](ideas/BN/idea.md) | [Program](programs/BN/README.md) | — |

## Cheap primitives

| ID | Focus | Idea | Program | Report |
|---|---|---|---|---|
| BO | Input dependencies | [Maintaining a first match across edits](ideas/BO/idea.md) | [Program](programs/BO/README.md) | — |
| BP | Shared work | [When to fold a shared transformation into several outputs](ideas/BP/idea.md) | [Program](programs/BP/README.md) | — |
| BQ | Repeated actions | [Jump over verified repetitions in a dense byte frame](ideas/BQ/idea.md) | [Program](programs/BQ/README.md) | — |
| BR | Queued requests | [Share scans across a queue of sliding windows](ideas/BR/idea.md) | [Program](programs/BR/README.md) | — |
| BS | Demand-driven evaluation | [Skip a selector when both outputs agree inside the gate](ideas/BS/idea.md) | [Program](programs/BS/README.md) | — |
| BT | Index admission | [Count demand before building a frequency table](ideas/BT/idea.md) | [Program](programs/BT/README.md) | — |
| BU | Bounded caches | [Reuse adjacent ranges without materializing keys](ideas/BU/idea.md) | [Program](programs/BU/README.md) | — |
| BV | Memory layout | [Run a byte pipeline on its alphabet](ideas/BV/idea.md) | [Program](programs/BV/README.md) | — |
| BW | Ordering | [Reordering short-circuit checks with first-hit counts](ideas/BW/idea.md) | [Program](programs/BW/README.md) | — |
| BX | Certificates | [Retaining a first match across edits](ideas/BX/idea.md) | — | — |
| BY | Immutable snapshots | [Share a result across a verified batch](ideas/BY/idea.md) | [Program](programs/BY/README.md) | — |

## Adverse inputs

| ID | Focus | Idea | Program | Report |
|---|---|---|---|---|
| BZ | Input dependencies | [Validate a cached computation from either side](ideas/BZ/idea.md) | [Program](programs/BZ/README.md) | — |
| CA | Shared work | [Protect intermediate values until a batch commits](ideas/CA/idea.md) | [Program](programs/CA/README.md) | — |
| CB | Repeated actions | [Skip repeated transitions and replay their exact effects](ideas/CB/idea.md) | [Program](programs/CB/README.md) | — |
| CC | Queued requests | [Coalescing queued Boolean updates without losing intermediate answers](ideas/CC/idea.md) | — | — |
| CD | Demand-driven evaluation | [Bound reverse demand analysis by the operations it keeps](ideas/CD/idea.md) | [Program](programs/CD/README.md) | — |
| CE | Index admission | [Index a prefix on its second scan](ideas/CE/idea.md) | [Program](programs/CE/README.md) | — |
| CF | Bounded caches | [Cache repeated work on borrowed blocks](ideas/CF/idea.md) | — | — |
| CG | Memory layout | [Use a required output column as the filtered index](ideas/CG/idea.md) | — | — |
| CH | Ordering | [Reorder two likely vetoes with a bound on wasted checks](ideas/CH/idea.md) | — | — |
| CI | Certificates | [Reuse threshold decisions while rows and branches change](ideas/CI/idea.md) | [Program](programs/CI/README.md) | — |
| CJ | Immutable snapshots | [Reuse ordered outputs with one generation of change masks](ideas/CJ/idea.md) | [Program](programs/CJ/README.md) | — |

## Little caller guidance

| ID | Focus | Idea | Program | Report |
|---|---|---|---|---|
| CK | Input dependencies | [Watching one decisive row](ideas/CK/idea.md) | — | — |
| CL | Shared work | [Reuse a calculation by learning the fields it reads](ideas/CL/idea.md) | [Program](programs/CL/README.md) | — |
| CM | Repeated actions | [Automatic jumps in deterministic byte loops](ideas/CM/idea.md) | [Program](programs/CM/README.md) | — |
| CN | Queued requests | [Sharing a calculation across nonadjacent queued edits](ideas/CN/idea.md) | — | — |
| CO | Demand-driven evaluation | [Derive a demand test from the decision routine](ideas/CO/idea.md) | [Program](programs/CO/README.md) | — |
| CP | Index admission | [Index rows on their second visit](ideas/CP/idea.md) | [Program](programs/CP/README.md) | — |
| CQ | Bounded caches | [Reuse before slicing](ideas/CQ/idea.md) | [Program](programs/CQ/README.md) | — |
| CR | Memory layout | [Recognize a strided byte layout from ordinary slice bounds](ideas/CR/idea.md) | [Program](programs/CR/README.md) | — |
| CS | Ordering | [Reorder a conjunction from its first failures](ideas/CS/idea.md) | [Program](programs/CS/README.md) | — |
| CT | Certificates | [Reusing a result across comparison boundaries](ideas/CT/idea.md) | — | — |
| CU | Immutable snapshots | [Reuse consecutive map outputs by recording which tasks read each value](ideas/CU/idea.md) | [Program](programs/CU/README.md) | — |
