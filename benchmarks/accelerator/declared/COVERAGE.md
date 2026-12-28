# How many applications can describe a safe lookup table?

Each application team reviewed its [published generator and callbacks](../README.md) without new timings. The [99 declarations](contracts.json) cover the same two traffic patterns. We asked for a positive size up to 4,096 such that every key lies in `range(size)` and both stages are defined for *every* key in that range in every generated state. The limit is an experimental budget. Library callers can use larger ranges. The optional `octets` claim means the final values also fit in one byte.

| Decision | Applications |
| --- | ---: |
| Proposed range | 33 |
| Out of budget | 62 |
| Holes in the range | 3 |
| Negative keys | 1 |

Twenty-six of the 33 positive declarations also proposed a byte bound. Each record contains the reasoning and one edge case. A declined declaration can still have a different efficient representation. In particular, a key space with holes can support a dictionary over just the valid keys.

Run `python3 -I -B -S survey.py` from this directory in a trusted source checkout. The survey uses the checkout's [table API](../../../docs/tables.md). The initial check used commit `940c2f9eafeca5cba0f15d1fde9f8440626867d4` for package code. For seeds 1 and 2 it recomputes all scores and outputs in every offered domain after every update. It checks the byte guarantees, validates the requested positions and compares the result with the engine, including full ranking ties. The public study uses separate fresh inputs for timing.

CPython 3.10.22, 3.13.18 and 3.15.3 each passed all 132 generated streams, covering 4,391 frames, 707,097 requested positions and 3,150,673 domain positions. These counts describe the checks. They cannot prove a declaration for every possible state or predict the cost of a table that reuses unchanged values.
