# Quoting two stationery kits from shared stock

This application uses the integer half-plane checks in target AP with
operation `clip`. A wholesaler quotes writing kits and drawing kits from
one inventory snapshot. A component row gives the quantities used in
each kit and the total available. For a quote of x writing kits and y
drawing kits, a row (a, b, c) requires a × x + b × y ≤ c. Equality is
allowed. Every component must fit. Quotes are alternatives, so each
returns a Boolean without reserving stock or changing later answers.

## Two order streams

Both jobs use the same 28 synthetic component rows, including shared
supplies and items used by only one type of kit. Stock varies around a
replenishment plan. Each job processes 384 quotes in arrival order.

* **Ordinary** covers 48 buyers. Each compares eight consecutive splits of
  a fixed order of 8 to 32 cartons. Every carton contains 12 identical kits.
  Moving one carton from drawing to writing changes the mix while keeping
  the total fixed.
* **Adverse** checks independent carts in individual units. Each asks for
  0 to 210 writing kits and 1 to 210 drawing kits. Both quantities vary
  from cart to cart.

The constraints describe component use. The order of the checks follows
the stock list, and the quotes follow purchasing decisions. A component
can limit several successive splits, and a feasible split has no failing
check. Neither stream assumes a rotating sequence of failures. Individual
orders can also produce many more distinct writing quantities.

## Specialist and limits

For nonnegative data, divide the available amount by each positive
consumption rate and round down. The tightest bounds on x and y enclose
all feasible quotes. A mixed rule satisfied at the upper corner of that
box holds everywhere inside it. Only the other mixed rules need checking.

When a writing quantity first occurs inside the box, the specialist
subtracts its consumption from stock and computes how many drawing kits
the remainder allows. It caches this ceiling by x for the current call.
Later quotes with the same x need only the bounds and a comparison.
Signed rules or coordinates use a direct scan where the box argument
does not apply.

With R rules, Q quotes, U distinct writing quantities inside the box and
P remaining mixed rules, expected work on nonnegative data is
O(R + Q + U × P). Extra space is O(P + U) plus the ordered answers.
A stream with few repeated quantities can pay for many divisions. A
direct scan may reject an order on its first comparison. The specialist
requires stable stock levels throughout a job.

Run `python3 -B check.py /path/to/trial.py` on Python 3.10 or later to
compare all four methods with the defining inequalities.
