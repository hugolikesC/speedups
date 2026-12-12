# Shop orders and promotion planning

`workload.cases(seed)` builds two price calculation graphs. Each entry contains `(initial, nodes, targets, frames)`. Start with the initial inputs. For each frame replace the listed inputs, evaluate the nodes in order and return the complete tuple of targets. The first frame has no edits.

| Case | Inputs | Nodes | Targets | Frames | Node calls for a full replay |
|---|---:|---:|---:|---:|---:|
| order-entry | 265 | 350 | 78 | 96 | 33,600 |
| promotion-planner | 398 | 708 | 30 | 64 | 45,312 |

Every node contributes to at least one target. Money is in integer cents and rates are in basis points, where 100 points represent 1%. Round discounts and taxes to the nearest cent, rounding a half cent up. A zero budget balance counts as within budget.

## Order entry

A clerk works through 64 products in eight sections. An edit changes a quantity, corrects a unit price, updates a coupon, toggles a section exemption or raises the spending limit. Accepting a field can resubmit its current value. Each edit after the initial frame supplies one field.

Each line takes the larger saving from a coupon on the whole line or a free item in every complete group of a specified size. A group size of zero disables that offer. For example, at 105 cents per item with a 10% coupon or every third item free, one item costs 94 cents and three cost 210 cents. Each section applies tax once to its discounted subtotal.

The input blocks are quantities, unit prices, group sizes and coupon rates, each in product order, followed by eight tax rates and the budget. Targets are the 64 discounted lines before tax, the eight section totals including tax, then item count, savings, tax, amount due, remaining budget and the label `within` or `over`.

## Promotion planner

A retailer compares four offers for the same week in each of 16 branches. Branches share list prices, costs and margin rules for 96 products in six departments. Changing branch replaces 200 local fields. Within a branch the base discount rises from 5% to 10%, 15% and 20%. That single change reaches every department.

Each department adds its own bonus to the base discount. The minimum selling price is the unit cost divided by one minus the required gross margin fraction, rounded up to a cent. The minimum can limit a markdown. If it exceeds the list price the item stays at list price.

The model increases baseline demand by the fraction actually cut from the list price, rounds down to whole units and caps sales at available stock. The proposals are alternatives, so sales under one proposal do not deplete the next. Markdown spend is the realized cut times units sold. The budget is advisory.

Inputs are list prices, unit costs, six margin rates, stock, baseline demand, six bonuses, the branch budget and base discount. Targets are units sold, revenue, gross profit and markdown spend for each department in turn, followed by the same four branch totals, remaining budget and status.

## Checks and limits

Run from this folder with Python 3.10 or later. Only the standard library is needed.

```sh
python3 -B -bb check.py
```

The checks replay both seeds, compare every target with independent calculations, verify that all computations are reachable and exercise rounding, stock and budget boundaries. On seeds 1 and 2 the clerk resubmits unchanged values 11 and 13 times respectively. Switching branches changes between 165 and 198 input values across the two draws.

The offers and tax rules are synthetic. The demand model illustrates how a price change can affect several forecasts. It uses no observed sales data.
