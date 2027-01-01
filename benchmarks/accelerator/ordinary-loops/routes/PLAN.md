# How far can a Python wrapper reach on its first call?

The [0.36 comparison](../expressions/RESULTS.md) reached three or four of 24 varied tasks. Read the functions it missed. Four useful patterns suggest broader support, including a calendar overlap, a total based on digits, a walk through a routing table and a tariff that changes inside a temporary value. For this development effort the 24 varied programs are known inputs. They cannot serve as new evidence of transfer.

## Before implementing

Use six separate [examples](applications) in each of those four families. They are written for the proposed interface. Include a second collection with alternative ways to write the same calculations and leave unfamiliar functions on the ordinary path. Report old and new coverage separately. Compare each result with the original at manageable sizes and check the small examples against an independent calculation. Check errors, negative inputs, empty ranges, changed callables, untrusted argument types and source mismatches. Verify each very large shortcut against an independent exact calculation before timing.

- Intersections of two built-in ranges can use the first common entry and the spacing between matches. Preserve descending ranges, empty intervals and Python errors for zero steps.
- A total over base digits can count whole cycles of each digit position. Respect the difference between leading zeros and an actual zero digit. Reject a digit calculation unless the loop makes progress.
- For a walk through a table with one successor per entry, follow the initial path and use an exact cycle sum to jump ahead. Include input validation. Preserve the order of state changes and charges. Never cache a table or a result across calls.
- An intermediate price can depend on a comparison. Split its use into two polynomial charges if their exact bounds and branch conditions are supported. Include examples with large constant terms. Leave any expression that could have different exception behavior alone.

## Compare the full cost

Use lengths 8, 200,000 and 1,000,000 on the 24 targeted functions. Include every fallback. Compare the ordinary function with creating and calling a wrapper once in memory (modules already loaded) and in a fresh process (empty or prepared bytecode directory). The launch clock includes interpreter start, file and input processing, import, analysis, calculation, printing and exit. Verify answers after stopping the clock. Use three shuffled blocks per job and a second pass with order reversed and a new input seed. Use CPython 3.13 and 3.15. File pages may be warm. Exclude installation and fixture generation.

Revisit [the earlier 24 varied tasks](../broader/applications) at 64 and 100,000 positions in an existing interpreter, using the two earlier seeds. Include 0.36 and the original function there, with seven blocks and the same first-call boundary. Report ratios of sums of per-job medians, costs of small inputs, individual wins, slowest cases and counts per family. A gain requires a ratio of at least 1.10 on both passes within one environment. Where group membership differs between passes, report it. Keep the varied and targeted results separate.
