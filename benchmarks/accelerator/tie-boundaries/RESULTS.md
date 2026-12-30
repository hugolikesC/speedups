# Where the second key matters

Each build ran 42 rounds per job on the same 4,096 rows for each application. The [plan](PLAN.md) describes the seven jobs and the predeclared order. Times are median milliseconds for one ranking with code and data ready in memory. Divide control time by Native time in each round and take the median of the 42 ratios. Values above one favor Native.

The five lamp requests vary the number of places or the work to get an arm length. L8 and L64 request 409 lamps with eight and 64 extra arithmetic steps per check. Both rail jobs request 409 rows. Split shortens 256 rails by one millimetre.

All methods called the first key 4,096 times per job. Pairs also called the second key 4,096 times. The Keys column counts second calls for each of Buckets and Native. The last two columns show wins, ties and losses for Native.

## CPython 3.13.18

| Job | Limit | Keys | Pairs ms | Buckets ms | Native ms | Pairs ÷ Native | Buckets ÷ Native | vs Pairs | vs Buckets |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| L408 | 408 | 408 | 1.140146 | 0.353083 | 0.263813 | 4.31893× | 1.33586× | 42 / 0 / 0 | 42 / 0 / 0 |
| L409 | 409 | 412 | 1.137833 | 0.352125 | 0.263605 | 4.31623× | 1.33536× | 42 / 0 / 0 | 42 / 0 / 0 |
| L412 | 412 | 412 | 1.135520 | 0.351666 | 0.263709 | 4.29835× | 1.33555× | 42 / 0 / 0 | 42 / 0 / 0 |
| L8 | 409 | 412 | 1.833249 | 0.423459 | 0.334250 | 5.47692× | 1.26600× | 42 / 0 / 0 | 42 / 0 / 0 |
| L64 | 409 | 412 | 5.128063 | 0.757834 | 0.664416 | 7.73146× | 1.14039× | 42 / 0 / 0 | 42 / 0 / 0 |
| Equal | 409 | 4096 | 1.885021 | 1.447729 | 1.537708 | 1.22766× | 0.94181× | 42 / 0 / 0 | 0 / 0 / 42 |
| Split | 409 | 4096 | 1.911895 | 1.481666 | 1.537937 | 1.24387× | 0.96291× | 42 / 0 / 0 | 0 / 0 / 42 |

Changes in paired speedup relative to L409, in ratio points. For each round subtract the L409 ratio from the changed ratio, then take the median.

- L8 against Pairs +1.16438 and Buckets -0.06891.
- L64 against Pairs +3.40274 and Buckets -0.19166.

The median within-round Native time minus Buckets time was +89.500 µs for Equal and +57.083 µs for Split. The paired change in that gap, Split minus Equal, was -33.209 µs. A positive gap means Native took longer.

[Raw observations](py313.json)  `b9d475d82270af60c9d266c861636917d78f76b0ac4a64987a576f391031a643`

## CPython 3.15.3

| Job | Limit | Keys | Pairs ms | Buckets ms | Native ms | Pairs ÷ Native | Buckets ÷ Native | vs Pairs | vs Buckets |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| L408 | 408 | 408 | 1.127313 | 0.382792 | 0.294563 | 3.82960× | 1.29871× | 42 / 0 / 0 | 42 / 0 / 0 |
| L409 | 409 | 412 | 1.129021 | 0.381750 | 0.293812 | 3.84437× | 1.29912× | 42 / 0 / 0 | 41 / 0 / 1 |
| L412 | 412 | 412 | 1.126271 | 0.380812 | 0.293854 | 3.82675× | 1.29584× | 42 / 0 / 0 | 42 / 0 / 0 |
| L8 | 409 | 412 | 1.569479 | 0.428250 | 0.341438 | 4.59044× | 1.25432× | 42 / 0 / 0 | 42 / 0 / 0 |
| L64 | 409 | 412 | 3.741729 | 0.649125 | 0.557770 | 6.69245× | 1.16274× | 42 / 0 / 0 | 42 / 0 / 0 |
| Equal | 409 | 4096 | 1.909166 | 1.494375 | 1.635667 | 1.16677× | 0.91401× | 42 / 0 / 0 | 0 / 0 / 42 |
| Split | 409 | 4096 | 1.944583 | 1.525626 | 1.641312 | 1.18316× | 0.92922× | 42 / 0 / 0 | 0 / 0 / 42 |

Changes in paired speedup relative to L409, in ratio points. For each round subtract the L409 ratio from the changed ratio, then take the median.

- L8 against Pairs +0.75301 and Buckets -0.04180.
- L64 against Pairs +2.86124 and Buckets -0.13584.

The median within-round Native time minus Buckets time was +141.333 µs for Equal and +115.854 µs for Split. The paired change in that gap, Split minus Equal, was -26.480 µs. A positive gap means Native took longer.

[Raw observations](py315.json)  `73cc348c986463bc20e39df1f2ef5cf85a7e082907035f17c9b1575718165f54`

## Limits

This comparison uses two known synthetic applications on one Mac. The extra arithmetic is artificial. The second key and output stay the same on L409, L8 and L64. Changing cut lengths can also change which rows qualify. These trials include within-call setup and tuple construction. Loading, generating inputs and checking answers were separate. The interpreter and hardware could warm up. These records cannot establish the cost of a fresh process or attribute a gap to one implementation detail.

[Job and source lock](jobs.json)  `f931b1f2bf84a880cd170e7f958864ce059567a0acf1fd39e705f6d6b54e8743`
