# Dashboard tiles under changing filters

A service desk changes a few records while its staff monitor the same queues.
A campaign analyst changes the meaning of dozens of tiles with a single click.
Both dashboards need to decide which items to display, which to emphasize and
how to format them.

`workload.cases(seed)` returns two samples keyed by name. Each contains
`(initial, count, compute, frames)`. Start with the input tuple and apply each
frame's replacements together, even if its request tuple is empty. Return one
answer per request in order, including duplicates. To evaluate question `q`,
`compute(q, read, ask)` reads current inputs with `read(i)` and asks lower
numbered questions with `ask(p)`. All observations are generated locally.

## Ticket triage

`ticket-triage` has 496 inputs, 335 questions and 108 frames. Eight product
queues each contain ten tickets. Each ticket can move between six support
teams. Its response budget follows the assigned team, with a temporary limit
taking precedence over the normal limit. Plus accounts get half that many
minutes, rounded down.

The margin is the budget minus the forecast response time. A margin of 0 to
15 minutes adds one priority level. A negative margin adds two. Priority is
capped at 3. A manual priority replaces this calculation, even when set to
zero. Team and priority filters apply to both cards and badges. Closed tickets
are hidden and held tickets appear only in the backlog view. A hidden card
returns `None`. A detailed card adds the signed margin to its label.

The dashboard shows urgent and critical counts per queue and in total, a page
of cards and a pinned inspector. The inspector repeats one card request and
asks for raw margin and priority even if the card is hidden. Most refreshes
alter just a few ticket fields. Saved views and team limits change less often.
Three background refreshes carry edits with no requests.

## Campaign spotlight

`campaign-spotlight` has 582 inputs, 336 questions and 120 frames. Six
portfolios each contain six campaigns. The analyst can select any of three
weeks, each with a preceding week for comparison. The selected traffic can
come from phones, desktops or both. A combined rate uses combined counts.
Rates are orders per 10,000 visits, rounded to the nearest integer with ties
rounded up. Zero visits give an unavailable rate. Comparisons subtract the two
rounded rates and display the difference in basis points.

The analyst selects visits, orders or rate, sets a minimum current visit
count and ranks by current level, strictly positive gain or strictly positive
loss magnitude. A missing comparison prevents a gain or loss ranking. In the
level view a missing comparison can display as `n/a`. The highest score wins
each portfolio's featured tile. Ties favor the lowest campaign number. A
portfolio with no qualifying campaign returns `None`.

Featured tiles share scores and labels with a scrolling page and a focused
detail panel. Selectors change frequently, redirecting queries to different
input cells. Late traffic can arrive while a period or device is hidden.

## Verification

Run `python3 -B check.py` with Python 3.10 or later. The check builds an
independent flat report for every frame, evaluates requests with a fresh
per-frame memo and checks the remaining questions separately. It checks
values, types, bounds, ordering and nesting. The deepest path has six calls.

| Case | Seed | Requests | Reached pairs | Changed answers / shared questions | Same answer after dependency change |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ticket triage | 1 | 4,810 | 20,723 | 581 / 19,437 | 204 |
| Ticket triage | 2 | 4,480 | 21,006 | 680 / 19,775 | 189 |
| Campaign spotlight | 1 | 4,884 | 29,268 | 12,567 / 26,670 | 422 |
| Campaign spotlight | 2 | 4,434 | 27,027 | 9,812 / 24,254 | 228 |

A reached pair counts one question once per frame, including nested calls.
Shared questions are reached in both frames of an adjacent pair. The last
column counts shared questions whose direct input or child sets changed
while their answer stayed equal. For example, a ticket can move to a team
with the same response budget. Its margin must now track the new team’s limit.

These counts describe synthetic interactions. They exclude rendering,
network latency and the cost of maintaining dependencies. They do not
predict a runtime improvement.
