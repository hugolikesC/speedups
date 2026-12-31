# Frame budgets in scripted game replays

Synthetic sessions run a baseline or trial build in one of twelve arenas. Arena and graphics settings influence load. During active play the trial shifts some work from CPU to GPU. Each processor reports signed timing bands from two below budget to two above.

Group sessions by arena. Join each session to its phases and frame pacing windows. Within a phase, pair every CPU summary with every GPU summary. Each pair counts once per session window, including duplicate observations.

Multiply both bands by the build sign, phase importance and missed-frame flag. The baseline sign is negative and active play counts double. On-time windows contribute zero to the weighted total.

The capture stops after n CPU summaries. With one to four GPU summaries per phase and one to four windows per session, counts span n to 16n. This contrast combines independent samples and cannot establish frame-level correlation.
