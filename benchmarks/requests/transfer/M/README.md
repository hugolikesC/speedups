# Factory availability

A production dashboard follows 16 factories in four regions. Each factory
has four banks of eight machines. A machine can take a job when it is ready,
its current shift covers it and the factory is open. The report measures
current eligibility. It makes no prediction about queues or future output.

`workload.cases(seed)["factory-availability"]` returns
`(initial, count, compute, frames)`. For each page, apply all edits before
answering the ordered requests. Empty pages still update the board.

## Register and query layout

The 208 input slots contain 64 readiness masks, 64 day staffing masks, 64
night staffing masks and 16 shift selectors in that order. Each mask is an
integer from 0 to 255. The high bit represents the first machine in a bank.
A selector is 0 for day, 1 for night or `None` for a scheduled closure.

| Question IDs | Answer |
| --- | --- |
| 0–63 | Machines ready under day staffing, one mask per bank |
| 64–127 | Corresponding night masks |
| 128–191 | Active mask per bank, zero when closed |
| 192–703 | Individual machine availability as 0 or 1 |
| 704–719 | Available machine count by factory |
| 720–723 | Count by region |
| 724 | Total across all factories |

A live bank asks only for its selected roster. The two hypothetical rosters
remain queryable during a closure. Eight machine indicators and the factory
total share the same active mask. Looking up a machine takes a shift and a
bit test once that mask is known.

## Workload and direct control

The synthetic day spans 120 twelve-minute intervals. Shift handovers are
staggered across four time zones. Short interruptions clear automatically,
and staffing can change before a shift starts. The central display, local
inspection pages and hourly roster comparisons share some requests. Six
updates occur between polls. The busiest page requests 111 answers.

`special(initial, count, compute)` builds a board for this exact layout.
It prepares a 256-entry table of eight-bit expansions and indexes current
answers by question ID. On a page it coalesces changed inputs by bank.
A selector edit touches all four banks at that factory. Each affected bank
refreshes both hypothetical masks, even when closed. If its active mask
changes, the board replaces its eight bits and adds the population difference
to the factory, region and network counts. Equal populations can still give
different machine bits.

This maintains each total as the sum of the current bank populations.
Untouched banks have unchanged inputs. A final indexed gather preserves
request order and duplicates. With fixed bank width, page work scales with
edits, affected banks and requested answers. The board pays for its layout
up front and maintains every bank even when the page asks for very little.
It assumes valid registers and implements this schema directly.

## Check

Run `python3 -B -bb check.py` with Python 3.10 or newer. A fresh recursive
memo answers each page. A separate reconstruction uses strings of binary
digits to check machine order and totals. Additional checks exercise all
256 masks, hidden roster edits, reopening, reused dictionaries, empty pages
and retained replies.

Both seeds request all 725 IDs over 8,490 requests. The per-page memo
reaches 19,150 distinct question and page pairs on seed 1 and 19,154 on
seed 2. The deepest dependency chain has five questions. These counts
describe sharing and demand only.
