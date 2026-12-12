# Production schedules with changing requests

Run `python3 -B check.py` with Python 3.10 or newer. This directory uses only the standard library. Both cases are synthetic. They use a private `Random(seed)` and derive bounded integers from the 53 bits of each `random()` draw, rejecting an incomplete final interval.

Each value in `workload.cases(seed)` is an `(initial, count, compute, frames)` tuple. For every frame, replace the edited input slots before answering the requested question IDs in order, including repeats. An empty request still updates the inputs. `compute(q, read, ask)` reads inputs and asks lower-numbered questions as needed. Times are integer minutes and `None` as an answer means unavailable.

## Desk assembly quotes

The catalog has 12 worktops, eight frame styles and three drawer units. Each quote asks when one configuration could be ready against the current shop calendar. Quotes are independent alternatives. They consume no stock or capacity.

A stocked component is ready immediately. Otherwise the shop waits for the earlier available supplier and its own prep station, then fabricates the component. In-house assembly joins the worktop and frame at a jig before fitting drawers. An approved partner can instead receive loose parts and assemble the whole desk, bypassing that jig.

The 120 input slots track stock, delivery estimates, processing times, station availability, partner approval and transport. A customer browses three finishes at a time with two pinned comparisons. The page shifts by one finish every three refreshes. Sparse edits include a delayed delivery hidden by finished stock, a stockout and equipment closures. Frames 20 and 64, numbered from zero, carry edits without requests.

## Garment shift plans

Each of 48 shifts has an initial plan and a revision after receiving updates. Eight lines each process ten jobs in fixed order. The 462 slots describe blank arrivals, artwork, shared materials, prep stations, line availability, equipment rates and order details. A card shows a line's projected finish and every job's finish and deadline slack. Five line cards are requested at once. The selection moves between plans.

A job can use a prepared screen or a transfer kit unless the customer requires one method. The job waits for the blank, the appropriate design kit and the preceding job. It then needs setup and processing time proportional to lot count. Each line chooses the earliest feasible finish. Starting a subsequent job later cannot improve its finish under these rules, so picking the earliest completion at every step is sufficient. An unavailable required method blocks the rest of that line. Negative slack indicates lateness.

Kits cover the entire shift. The model excludes route-dependent changeovers, resource contention between lines and queue reordering. New shifts replace much of the board, and a revision can change a chain of dependent jobs.

| Case | Input slots | Questions | Meaning of increasing question IDs |
| --- | ---: | ---: | --- |
| `desk-assembly-quotes` | 120 | 1,006 | Blanks 0–22, components 23–45, joined pairs 46–141, route estimates 142–717, quotes 718–1005 |
| `garment-shift-plans` | 462 | 352 | Kits 0–31, job releases 32–191, finishes 192–271, slack 272–351 |

## Checks

The checker compares ordered responses with independent, eager calculations and checks every unrequested question as well. It tests 384 desk combinations of stock, outages, approvals and transport. For each garment job it builds the set of all attainable finish times under permitted route choices and compares the earliest to the scheduler. Each case has 96 frames.

| Seed | Case | Requests | Reached pairs | Peak depth | Changed slots | Unavailable answers |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | Desk | 6,956 | 23,854 | 5 | 82 | 30 |
| 2 | Desk | 6,956 | 23,563 | 5 | 82 | 30 |
| 1 | Garment | 10,080 | 20,384 | 13 | 20,263 | 109 |
| 2 | Garment | 10,080 | 20,367 | 13 | 20,262 | 141 |

Reached pairs count each question once per frame during the requested traversal. Depth includes the requested root and follows dependencies even when a child is already cached. Changed slots count effective replacements across all frames. These are workload counts without timing measurements.
