# Shared copy room credits

Each department shares a printing allowance. A history starts with an
integer balance from 0 to 240. The answer is the remaining balance after
all events, in the original order of departments.

| Code | Event | Change to available credits |
| --- | --- | --- |
| 0 | Monochrome page | Spend 1 |
| 1 | Color page | Spend 4 |
| 2 | Daily allocation | Add 80 |

Unused credits carry over up to 240. Pages always print. Charges beyond the
available allowance go to a separate bill, leaving zero credits. No event
resets the balance for every starting state. For example, from 5 credits,
two color pages leave 1 and then 0. An allocation followed by a monochrome
page leaves 79.

## Workload

A local seeded generator produces 44 department histories covering 24 to
32 working days each. Each room prints a recurring five-to-eight-page
packet with a color cover and sometimes a color chart. A day begins with
the allocation, followed by six to ten copies and a burst of two to eight
individual pages. The table is fixed across seeds.

## Manual implementation

The specialist accepts arbitrary event sequences for this table. It searches
backward for allocations. Between allocations every charge reduces the
balance, so a run costs its page count plus three times its color count.
The byte searches and counts operate directly on the input.

For a balance b entering the processed suffix, the final balance is b plus
a shift, clamped to the interval from low to high. Initially the shift is
zero and the endpoints are 0 and 240. Prepending a charge subtracts its
cost from the shift and can lower only the upper endpoint. Prepending an
allocation adds 80 to the shift and can raise only the lower endpoint.
The endpoints give the results for inputs 0 and 240. If they coincide,
every possible earlier balance gives the same answer.

Worst-case work is linear in the number of histories and event bytes.
There is constant working space per history beyond input and output. A
balanced sequence may require the entire history. This approach needs
backward access and would need different rules for indivisible purchases,
overage totals or a complete ledger.

Run `python3 -B check.py` with Python 3.10 or newer to compare against
chronological table replay on both seeds, short exhaustive sequences,
every single transition, empty inputs and long boundary cases.
