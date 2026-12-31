# Group labels must appear in signed numeric order

A dictionary can preserve the order of first matches even when the totals are correct. Two rows labeled 1 and 0 expose this mistake. Other cases mix negative labels, decimal widths and signed integer extremes. Groups whose weights cancel still need their place in the output.

One pair reverses both input tables. Its first matching label changes from 12 to −8, yet the ordered answers must agree. A branching join removes labels at different depths. The last case scrambles 32 consecutive labels while giving every group identical counts and totals. Exhaustive checks confirm that encounter order fails all eight cases.
