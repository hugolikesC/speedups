# Exercise bike console replay

A console test starts after two steady minutes and repeats a six-minute programme with two bursts at different brake settings. Each tick is one minute. The five counters report cadence in revolutions per minute, total half-turns, total mechanical work in joules, work in the latest minute and work across the last two minutes. Totals include the warm-up.

Cadence changes linearly within a minute, so the sum of the starting and ending RPM equals the number of half-turns. Each brake setting specifies whole joules per half-turn. Multiplication gives the minute’s work. The two-minute display adds that amount to the previous minute’s work, even across a programme boundary.

Every cycle restores the starting cadence and replaces both recent readings. Only the two cumulative counters grow, each linearly in elapsed time. The simulation assumes exact cadence changes and constant resistance within each minute. It omits sensor noise and mechanical losses.
