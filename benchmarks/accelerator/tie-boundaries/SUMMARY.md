# Why one more lamp needs four more checks

Select the first 408 lamps and Native checks 408 arm lengths. Ask for 409 and it checks 412. Ask for 412 and the count stays at 412. The extra work comes from deciding which lamp deserves the last place.

## Where to stop

The [catalogue](../ties/cases/confirmation/BZ.py) holds 4,096 lamps in 1,024 colours. Order them by colour code, then by arm length. Keep the original order whenever both match. Each colour comes in two lengths and two mounts, giving four lamps per colour.

The first 102 colours fill 408 places. The next place belongs to one of the four lamps in colour 103. The last of those four to appear in the shuffled catalogue might have the shortest arm. Two lamps tie at 320 mm. The one listed earlier wins. We can now fill the next three places without another length check.

[CW’s test](../ties/updates/CW.json) confirmed all three counts for Native, the compiled Chains method, and Buckets, a Python method that groups rows by colour. Both read all 4,096 colour codes. Pairs computes both fields for every row. Native’s median times for 408, 409 and 412 lamps were 0.2638125, 0.2636045 and 0.2637085 ms on CPython 3.13.18. On 3.15.3 they were 0.2945625, 0.2938125 and 0.293854 ms. The small timing differences show why four extra calls alone tell us little about elapsed time.

## What changes when a check takes more time?

[CX’s test](../ties/updates/CX.json) kept the 409-lamp answer fixed. Each extra arithmetic step subtracts the current value from 800. That switches 320 to 480 and back. After eight or 64 steps we check the original length was restored and return it. The work is artificial.

| Extra steps | Pairs ÷ Native, 3.13 | Pairs ÷ Native, 3.15 | Buckets ÷ Native, 3.13 | Buckets ÷ Native, 3.15 |
| --- | --- | --- | --- | --- |
| 0 | 4.31623× | 3.84437× | 1.33536× | 1.29912× |
| 8 | 5.47692× | 4.59044× | 1.26600× | 1.25432× |
| 64 | 7.73146× | 6.69245× | 1.14039× | 1.16274× |

Native saved 3,684 checks against Pairs. Those savings grew in value. Buckets and Native each paid for the same 412 checks. Their relative gap narrowed as that shared cost grew.

With 64 steps, Native took 0.6644165 ms on 3.13 and 0.5577705 ms on 3.15. Its own wait increased even as its lead over Pairs grew. Pairs took 5.1280625 and 3.741729 ms.

For each paired median, divide the control time by Native time within each round. Sort 42 ratios and average the middle two. For the original 409-lamp job on 3.15 this gives 3.84437× against Pairs. Dividing the separate medians, 1.129021 ms and 0.2938125 ms, gives 3.84266×. The two middle times for one method can come from different rounds than those for the other.

Native’s only loss to Buckets on a lamp job came in round 29 of the original 409-lamp request on 3.15. Native took 0.424750 ms and Buckets took 0.403208 ms.

## What if every row needs a check?

[CZ’s cabinet shop](../ties/updates/CZ.json) needs 409 rails sorted by cut length and then by assembly label, ignoring case and extra spaces. All 4,096 rails originally had the same length. We cut the rails on tickets 1 through 256 one millimetre shorter, preserving labels and positions. Both groups now contribute, with 256 shorter rails and 153 others selected. Every label still needs checking.

Buckets beat Native in all 42 rounds for both versions of the list on both builds. The median extra time for Native fell from 89.500 to 57.083 microseconds on 3.13 and from 141.333 to 115.854 on 3.15. Comparing the two gaps within each round gave median reductions of 33.209 and 26.480 microseconds.

The [plan](PLAN.md) interleaved seven jobs on one Apple Silicon Mac. All [1,764 timings](RESULTS.md) cover one call with data and modules ready in memory. Setup inside the method and the returned tuple counted. Startup, loading, generating inputs and checking results were separate. These two familiar synthetic inputs cannot predict performance on another catalogue or isolate the cost of a particular implementation choice.
