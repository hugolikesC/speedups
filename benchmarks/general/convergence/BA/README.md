# Daily color printing credits

A project shares a color printer allowance. Each independent ledger begins
with the balance at its own checkpoint. The report returns one final
balance per ledger, in input order. An empty history leaves the balance
unchanged. An empty batch returns an empty tuple.

Balances range from 0 to 120 page credits. Event 0 requests one color
page. With no credit the printer declines the request and records it
anyway. Event 1 adds the daily allowance of 24 credits, capped at 120.
The order of events matters. Starting at 118, a grant followed by nine
requests leaves 111. The same nine requests before the grant leave 120.

## Inputs

Each call to `cases(seed)` builds one transition table and 64 shuffled
histories. Half have at most nine requests since a recent checkpoint,
sometimes crossing a grant. Sixteen span 7 to 35 grants and sixteen span
182 to 273. Longer ledgers begin with a partial day. Each has a typical
weekday volume of 20 to 40 requests, with daily variation of up to six
and lighter weekends. The starting balance usually favors the high end
for light users and the low end for heavy users. A quarter of the time
it is sampled uniformly. These are synthetic scenarios.

## Manual implementation

`special` reads up to eight events directly through the table. For longer
histories it works backward, using byte search to locate each preceding
grant. Consecutive page requests between grants act as one subtraction
bounded below by zero.

The processed suffix maps an incoming balance to that balance plus a
shift, clipped to a lower and upper bound. Initially the shift is zero
and the bounds are 0 and 120. Prepending a run of requests subtracts its
length from the shift. This can lower the upper bound to 120 plus the new
shift. Prepending a grant increases the shift by 24 and can raise the
lower bound to the new shift. If a new bound reaches or crosses the other
one, every incoming balance yields the same answer and scanning stops.
Otherwise apply the remaining shift and bounds to the checkpoint balance.

Searches cover disjoint byte ranges. Worst-case work is linear in the
total events plus the number of histories, with constant working space
per ledger beyond the output. Repeated grants balanced by 24 requests
can require the full history. The method assumes this two-event policy
and a final balance only. It does not report individual refusals.

Run `python3 -B check.py` here on Python 3.10 or newer. The checks compare
the specialist with chronological table replay and verify the transitions,
both seeds, short event combinations, saturation, ordering and retained
answers.
