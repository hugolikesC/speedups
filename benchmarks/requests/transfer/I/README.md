# Pricing a website rebuild

An editor is preparing a quote for 96 bundles of pages in eight site sections. Each bundle uses one of six shared work recipes. A recipe gives the minutes of editing, design and review needed per page. The worksheet shows effort, the automatic estimate and the charge after any negotiated quote.

`workload.cases(seed)["content-rebuild"]` supplies `(initial, count, compute, frames)`. The editor works through one section at a time, keeping project totals and a selected row visible. A rate card can be saved with no cells requested. Reopening it or removing a fixed quote must reveal the updated calculations.

## Pricing rules

Multiply each role's hourly rate by its minutes, sum those products and divide by 60. Round once per page to the nearest cent, with half cents rounded up. Multiply that unit price by the page count for the automatic estimate. A fixed quote covers the entire bundle, including when its price is zero. An empty bundle always costs zero. A quote leaves the labor estimate available for scheduling.

The worksheet sums charges within each section and adds a reserve, rounded to cents on that section's subtotal. The balance is the spending limit minus the sum of the eight section totals. A zero balance is within budget.

## Cell layout

Inputs use plain integers in the inclusive ranges below. A fixed quote can also be `None`, meaning automatic pricing. Money is in cents.

| Input slots | Meaning | Range |
|---|---|---:|
| 0–95 | Pages per bundle | 0–10,000 |
| 96–191 | Recipe number | 0–5 |
| 192–287 | Optional fixed quote | 0–1,000,000,000 |
| 288–290 | Hourly rates for editing, design and review | 0–100,000 |
| 291–308 | Three role times per recipe, in minutes | 0–600 |
| 309–316 | Section reserve in basis points | 0–10,000 |
| 317 | Spending limit | 0–1,000,000,000,000 |

| Questions | Answers in order |
|---|---|
| 0–5, 6–11 | Per-page minutes and price by recipe |
| 12–107, 108–203, 204–299 | Bundle minutes, automatic estimate and charge |
| 300–307, 308–315, 316–323, 324–331 | Section minutes, subtotal, reserve and total |
| 332–335 | Project minutes, quote, balance and `within` or `over` |

## Specialist

`special(initial, count, compute)` returns a worksheet with `apply(edits, requests)`. It builds all cells up front and indexes the bundles using each recipe. It applies every replacement before refreshing the affected rows. Changing a recipe selection moves the row between index sets even when both prices are equal. A rate or recipe edit recalculates the six shared formulas and revisits users of changed results.

The specialist updates section minutes and subtotals by differences. It rounds the reserve on the new subtotal and adjusts the project quote by the change in the section total. Ordered lookups preserve duplicate requests. Only the current inputs, cells and recipe membership are stored.

This approach depends on the worksheet layout. It pays to initialize cells that may never be displayed. A shared rate can affect every bundle. All inputs are synthetic, with no taxes, currency conversion or task dependencies in the estimate.

## Checks

Run with Python 3.10 or later and the standard library.

```sh
python3 -B -bb check.py
```

Each seed has 96 frames and 3,656 requests. A fresh recursive memo per frame reaches 27,405 distinct frame and question pairs for seed 1 and 27,886 for seed 2. The deepest path contains nine calls. The checks compare every requested answer, verify all 336 cells after each update on another instance and exercise overrides, ties, silent saves and rounding boundaries.
