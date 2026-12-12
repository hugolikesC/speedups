# Simultaneous limits on two search orders

[Model and derivation](README.md) · [Archived hits](../fixture.json)

| Minimum common cap | Prefix files | Prefix ratio | Reduced | Approximate |
|---|---:|---:|---:|---:|
| Fixed | 31 | 22409/11306 | 22409/11306 | 1.982044932 |
| Expected | 37 | 706828353/379595163 | 235609451/126531721 | 1.862058377 |

With a natural cap of 1.10, the smallest possible small-first cap is 6717/623 (about 10.781701) for a fixed order and 2254907673/237188170 (about 9.506830) in expectation.

## If the eight-order factor has a budget

These are the smallest possible common caps on natural and small-first at each specified maximum factor versus the cheapest of all eight.

| Eight-order budget | Minimum fixed cap | Minimum expected cap |
|---:|---:|---:|
| 68718544835/11661037266 | infeasible | 68718544835/11661037266 |
| 139675/21892 | 422259/68342 | 374997433577369/87517532361454 |
| 8 | 37403/11180 | 51030552580/18903588467 |
| 10 | 375288/145631 | 177063136281/77671502432 |
| 15 | 91965/43909 | 3429483413/1762050779 |
| 25 | 22409/11306 | 235609451/126531721 |

## If the two order caps are specified

Across the 32 archived queries, natural costs 23,443,775 bytes, small-first 21,325,276 and the cheapest of eight per query 16,877,801. Both optimized factors below compare against all eight on every possible hit set. D and E stand for the exact common caps above. A dash leaves an order unprotected. Totals include six misses. Expected totals are rounded to a tenth of a byte.

| Natural cap | Small-first cap | Fixed factor | Expected factor | Fixed bytes | Expected bytes |
|---:|---:|---:|---:|---:|---:|
| – | – | 139675/21892 | 68718544835/11661037266 | 24,247,613 | 24,306,125.5 |
| 11/10 | 11/10 | infeasible | infeasible | – | – |
| 9/5 | 9/5 | infeasible | infeasible | – | – |
| E | E | infeasible | 139272226732872402/6516474354743957 | – | 22,955,174.0 |
| 19/10 | 19/10 | infeasible | 2565125924/142034355 | – | 23,005,255.4 |
| D | D | 118753/5411 | 13544961820091/992407146404 | 22,861,887 | 23,034,729.9 |
| 2 | 2 | 118753/5411 | 580181505/43888517 | 22,861,887 | 23,061,415.1 |
| 5/2 | 5/2 | 454165/41876 | 15519146199/1784225648 | 23,393,852 | 23,628,490.7 |
| 3 | 3 | 306479/37229 | 166052205714/22619090603 | 23,823,997 | 23,773,477.9 |
| 6 | 6 | 140753/21892 | 68718544835/11661037266 | 24,214,183 | 24,306,125.5 |
| 11/10 | – | 48351/2305 | 6016830161/395991830 | 22,639,562 | 22,657,426.0 |
| – | 11/10 | 680044/20323 | 2292549990093/88892507800 | 21,631,099 | 21,726,259.5 |
| 11/10 | 10 | infeasible | 1370553113/53130250 | – | 22,448,622.4 |
| 11/10 | 11 | 64027/2305 | 591033746/26565125 | 22,388,554 | 22,468,979.0 |
| 3/2 | 3 | 48764/2305 | 183547893/12625276 | 22,509,483 | 22,966,915.4 |
| 3 | 3/2 | 167792/5411 | 2856980225/175554068 | 22,974,881 | 22,899,921.1 |
