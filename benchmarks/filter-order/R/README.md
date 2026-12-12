# Three text filters

Run `python3 -B check.py` from this directory with Python 3.10 or later. Only the standard library is needed.

`cases(seed)` returns a list of three triples. Each contains a name, a tuple of predicates A, B and C, and a fresh list of distinct rows. Keep the original objects in input order wherever all three predicates pass. The texts are synthetic. Generation uses a local random generator. The regular expressions are fixed independently of the data and no answers are stored.

| Case | Rows | A | B | C |
| --- | ---: | --- | --- | --- |
| `r-pages` | 8,000 path strings | In the guides directory | Outside draft folders | Markdown or MDX source |
| `r-returns` | 3,600 support messages as dictionaries | Return or refund subject | Whole word return, refund or exchange in the body | Six-digit SO or WEB order reference |
| `r-notices` | 4,200 title and body lists | Coffee or café as a whole word after Unicode normalization and case folding | At least 36 words in the body | Title starts with Saturday or Sunday |

The largest batch uses cheap native string operations, so even a little extra bookkeeping can matter. Notices include composed, decomposed and mixed-width spellings. A short title check can skip normalization of an entire body.

## Why conditional rejection matters

Subject and body often describe the same issue. At seed 29, the request wording test B rejects 2,499 messages overall, more than the 1,815 rejected by the reference test C. But among the 720 subject matches, B rejects only 141 and C rejects 366. Testing A then C then B takes 4,674 calls versus 4,899 in the supplied order. Both retain the same 288 messages. Call counts alone cannot establish elapsed time because the predicates perform different work.

The check compares every Boolean to an independent parser for the generated text. It also checks all eight truth combinations, seeded regeneration, unchanged data, and result order and identity under all six fixed orders.

One CPython 3.15.3 run at seed 29 retained 953 pages, 288 messages and 338 notices. Across all three batches, the supplied order took 14.124 ms. The six fixed orders ranged from 7.706 to 16.314 ms. These are medians of five wall-clock timings per order, shuffled each round. They include result construction. Data generation took a separate 19.214 ms and answer checks were outside the timer. Timings vary with the interpreter and machine.
