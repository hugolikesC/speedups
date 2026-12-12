# Update a shop order as quotes change

Run from the repository root with Python 3.10 or newer.

```sh
python3 -B -m examples.queries.try_queries
python3 -B -m examples.queries.try_queries --items 23 --revisions 12
```

A local supplier sells packs of six. A wholesaler sells packs of ten.
The shop buys enough whole packs to cover each line at the cheaper price.
A rush line must use local stock. Delivery costs $12.95 below a $500
subtotal and is free at or above it. All amounts use integer cents.

Watch the first item. Its initial quote of $5.70 becomes $7.80 on rush
delivery. A new wholesale price arrives while the line is local only.
Increasing the quantity to 20 raises the rush price to $15.60. Returning
to normal delivery brings the new wholesale quote of $11.10 into play.
Each revision does this for one item. Try 23 items to cross the delivery
threshold during the updates.

The default run checks 185 answers across 37 views, plus 12 price updates
without requests. Each view includes the total twice for two panels.
The [checked Python engine](../../docs/nested.md) discovers dependencies as
it runs. The example also recalculates every line from scratch and updates
a running subtotal by hand. The latter can be especially effective here
because the code knows which line each edit affects.

## Optional native engine

On regular GIL-enabled CPython 3.10+ for macOS or Linux with a C compiler
and matching Python headers, build once into a new or empty directory.

```sh
binary="$(python3 -B -m speedups.fastqueries fresh-directory)"
python3 -B -m examples.queries.try_queries --binary "$binary"
python3 -B -m examples.queries.try_queries --binary "$binary" --items 120 --time
```

Load only a trusted binary built for the same interpreter. The default
run needs no compiler. The optional `--time` flag also works without a
binary. It rotates the starting method after the correctness pass and
prints median milliseconds for a complete history. Each run includes
fresh engine or subtotal setup, edits and answer tuples. Imports, order
generation, building, loading, answer checks and printing are outside the
clock. Short runs can be noisy. This example measures one pricing rule
and edit pattern.
