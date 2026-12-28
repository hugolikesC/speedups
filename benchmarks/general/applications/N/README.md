# Shelf replenishment by route

A handheld terminal opens a complete inventory export for each section on a short walk. The first screen shows how many shelf positions were checked, how many are empty and how many still have stock below the replenishment threshold. It lists the first item to visit in each category, in walking order. This lets the operator start with a stockout even if a low-stock item comes earlier.

`cases(seed)` supplies six full byte strings. The operator opens sections A and B, receives a revised B after a recount of three bays, then opens C, D and E. D has no assigned shelves and clears the screen. Only the recount deliberately reuses an earlier sheet. Each populated route has seven to ten aisles, 24 bays per aisle and eight slots per bay. The synthetic tab-separated fields are shelf, product code, quantity, minimum and status. A zero quantity gives OUT, a positive quantity below the minimum gives LOW, and all others give OK.

## Exact byte contract

The reader trusts the exported status field. Every LF completes one row, including a blank one. Only rows ending in the literal bytes `\tOUT\n` or `\tLOW\n` contribute to the corresponding alerts. There is no decoding, carriage return removal or field validation. An unfinished row contributes only boundary data.

`scan(data)` returns `(rows, out, low, head, tail)`. Both alerts are `(count, first)`. A missing first item is `None`. Otherwise it is a pair containing the one-based row number and up to the last 24 bytes of that row before the status tab. All generated item details fit. The head holds at most the first four bytes. The tail holds up to the last 28 bytes since the last LF, or from the start if there is no LF.

For example, a sheet starting with `A01-01-1\tP12345678\t0\t4\tOUT\n` gives `(1, b"A01-01-1\tP12345678\t0\t4")` as the first OUT item. It identifies the shelf, the product, its quantity and the minimum in one reply.

## Why merging works

A five-byte marker has just one LF, at the end. A marker spanning a cut must use one to four bytes from each side. Joining the left tail to the right head exposes all such markers, with room for 24 bytes of preceding detail. Neither side of this small join can contain a whole marker. Each count therefore adds the two local counts and any crossing match.

The earliest item comes from the left, then a crossing match, then the right, in that priority order. A right match on row one may need extra details from the left tail. All right row numbers advance by the left LF count. The right tail replaces the left once the right side contains an LF. Otherwise the open line continues. These rules reconstruct the exact summary of concatenation, so ordered merges associate and the empty summary is an identity.

## Manual control and checks

`special().apply(data)` works from the first sheet without retaining previous bytes. It finds the first occurrence of each marker, counts further matches only in the remaining suffix for that marker and counts line breaks over disjoint ranges in offset order. It uses built-in byte searches and bounded slices. Each call takes linear work and constant extra space. Even an unchanged sheet gets scanned again.

Run `python3 -B check.py` with Python 3.10 or later. A separate line parser checks both seeds, saved answers, independent readers, arbitrary binary data, split markers, a maximum-size sheet and both groupings of 1,728 triples of fragments.
