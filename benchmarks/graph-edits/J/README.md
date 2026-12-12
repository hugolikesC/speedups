# Recalculating operating budgets and purchase plans

These two synthetic spreadsheets exercise different reasons to recalculate a
formula. A bill can change two input cells and leave every report unchanged.
A revised demand assumption can affect ten product lines at once and change
the freight charge on a whole supplier order.

Run the checks with Python 3.10 or later and the standard library.

```sh
python3 -B -bb check.py
```

`workload.cases(seed)` returns a dictionary with two entries. Each value is
`(initial, nodes, targets, frames)`. Inputs occupy the first positions in a
single array. Append one value for each `(function, parents)` in order by
calling the function on the indicated earlier positions. Read the target
positions in order. Start with the empty first frame, then apply each frame's
input replacements cumulatively and return a complete result each time.

| Case | Inputs | Formulas | Targets | Frames | Formula calls if fully recalculated |
| --- | ---: | ---: | ---: | ---: | ---: |
| `j-budget-rollover` | 444 | 1,081 | 84 | 72 | 77,832 |
| `j-purchase-plan` | 324 | 448 | 85 | 72 | 32,256 |

## Department budget coverage

Each of twelve departments has a carry limit followed by twelve monthly
triples of allowance, bills and open orders. Amounts are integer cents.
The first month starts with zero carry. Each month funds bills and orders
up to the allowance plus carry. A shortfall is reported for supplemental
funding and creates no debt in the next month. Unused funds roll forward up
to the limit. Any excess expires.

The report starts with four fields per department in order — annual amount
funded, annual shortfall, first month with a shortfall (1–12 or `None`)
and closing carry. Then each month contributes three totals across all
departments — commitments, shortfalls and expired funds.

Corrections, allowance transfers and rescheduled invoices can change later
months. A zero balance or a capped carry can make two projections converge.
A limit edit affects all twelve carry formulas directly. Converting an open
order into a bill preserves the commitment. The 72 frames include three
empty refreshes counting the initial frame, 40 single edits and 29 pairs.

## Purchase planning

Each of 24 monthly stock snapshots supports three scenarios in sequence —
base, lower and higher demand. Each scenario specifies six department demand
multipliers in basis points and three exchange rates in millionths. Changing
scenarios replaces these nine inputs. A new month also refreshes forecasts,
stock on hand and inbound quantities. Hypothetical orders never update
future stock.

Each of 60 products has a base forecast, on-hand and inbound units, units
per carton and foreign cents per carton. Product `i`, starting at zero,
belongs to department `i // 10` and supplier `i % 3`. Round scaled demand
up to whole units, subtract stock and inbound units, then order the fewest
whole cartons covering any shortage.

After the 300 product cells and six demand multipliers come six inputs per
supplier — exchange rate, rebate threshold, rebate rate in basis points,
free-delivery threshold, freight charge and domestic budget. The exchange
rate specifies domestic cents per foreign cent in millionths.

Gross merchandise at or above the rebate threshold earns a rebate rounded
half up to foreign cents. Charge freight only when the discounted amount is
positive and below the free-delivery threshold. Convert the invoice including
freight and round half up to domestic cents. Headroom equals the domestic
budget minus this cost.

The flat report lists 60 carton counts, then seven fields per supplier —
gross, rebate, freight, invoice, domestic cost, headroom and status
(`over`, `at` or `within` budget). Four totals follow — cartons, extra units
bought due to carton rounding, domestic cost and headroom. Existing surplus
stock contributes nothing to extra units.

## Checks and scope

`check.py` builds each case twice for seeds 1 and 2. It verifies graph order,
reachability, value types and bounds, every intermediate result across
rebuilds and every report against an independent calculation. The references
use a signed monthly balance and exact rational arithmetic. Additional
fixtures cover a one-cent shortfall, zero orders, rebate and freight cutoffs,
half-cent ties, an exact budget match and a one-unit demand increase.

The cases use fictional terms and preloaded data. They omit taxes, settlement,
file parsing, user interaction and dependency discovery. The formula counts
describe a full replay. Actual runtime depends on the evaluator and workload.
