# Local repair can handle more than one exception

The first few matches in an edited document are a good place to retain partial work. Moving two visible matches in every batch makes the submitted method run a second prefix scan and then build a full index. The independent method keeps all hits through the furthest line inspected. It tests replacements in that prefix once, defers later lines and resumes forward scanning only when the visible result lacks hits. For n lines and w writes, this requires at most n + w byte searches.

| Seed and document edits | Direct | Full index | Submitted | Competitor |
| --- | ---: | ---: | ---: | ---: |
| 1 scattered | 2,146 | 608 | 163 | 147 |
| 2 scattered | 2,006 | 608 | 131 | 124 |
| 1 moving two matches | 1,870 | 608 | 832 | 142 |
| 2 moving two matches | 1,836 | 608 | 828 | 140 |

These are `find` calls including initialization. A separate replay counts them after verifying plain byte inputs. For the first moving case, the cursor tests 110 initial lines and 32 replacements. The submission tests 110 lines twice, performs eight checks on old and new versions, indexes 576 lines and tests 28 remaining replacements. Search lengths differ. Maintaining a sorted hit list can shift many references, and every call still copies the input references and returns the full answer sequence. No elapsed speedup follows from the counts.

## Other applications

* **Terrain.** Start with strict height records from the two ends. Each omitted point lies between samples at least as high. When the upper hull removes a candidate, store the rounded-down height of the chord covering it. An edit at or below its bound stays hidden unless the old hull falls. Only intervals touching a lowered old vertex can lose coverage. Recheck their interiors against the lower endpoint height and include any exceptions in the next hull pass. Many exposed samples or a large hull can erase the benefit.
* **Dependencies.** Locate the earliest destination whose maximum may change. Before it, every new edge fits the old times and every previously tight edge stays tight. Topological order makes that prefix exact. Recompute the suffix once using the final batch. A redundant tight edge changing early can cause nearly a full scan even if the times stay fixed.

The reusable idea is to retain enough evidence to locate the affected region. Each application still needs its own proof. Run `python3 -B -bb check.py path/to/trial.py` with Python 3.10+ and the trusted submission. The checks compare ordered replies and exact types against independent references, including batch prefixes, repeated writes and retained answers.
