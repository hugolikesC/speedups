# Development results for the heading scanner

**DL** ranks first and is the only choice for confirmation.

The ranking maximizes the lower of the two build medians. Ties use the other median and then alphabetical order. Selection uses exact ratios. These are exploratory results on the selection panel.

Each fresh process indexed 980 pages covering 5,170,908 UTF-8 bytes and 3,755 headings. 2 pages have no headings. The clock includes source compilation, first imports, regex setup, scanning and the ordered result. Interpreter startup, input loading and validation are outside the clock.

For each round, divide Reference time by the entry time. Above one favors the entry. W/T/L counts wins, ties and losses before rounding. The range spans all completed rounds for a complete arm. Ranks come from development. A dash marks an unavailable or inapplicable comparison. See the [plan](PLAN.md) and [guide](README.md).

## CPython 3.13.18

| Arm | Rank | Complete | Median ns | Range ns | Paired median | Ratio range | W/T/L |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Reference | — | 16/16 | 11466520.5 | 11251917–13568625 | — | — | — |
| DA | 3 | 16/16 | 7034562.5 | 6900167–7458459 | 1.62991 | 1.54377–1.96642 | 16/0/0 |
| DB | 2 | 16/16 | 6938270.5 | 6825500–7343375 | 1.66053 | 1.53706–1.96462 | 16/0/0 |
| DC | 11 | 16/16 | 10452687.5 | 10335416–11673583 | 1.08878 | 0.99205–1.16234 | 15/0/1 |
| DD | 14 | 16/16 | 12119750.5 | 11957166–13651416 | 0.94887 | 0.84690–0.99394 | 0/0/16 |
| DE | 4 | 16/16 | 7265854 | 7108125–7689708 | 1.58127 | 1.46783–1.86844 | 16/0/0 |
| DF | 7 | 16/16 | 10055854 | 9951625–12063250 | 1.13051 | 0.94782–1.35445 | 15/0/1 |
| DG | 15 | 16/16 | 12151625 | 12039417–12862166 | 0.94148 | 0.89822–1.10609 | 2/0/14 |
| DH | 5 | 16/16 | 7239104.5 | 7158917–9488083 | 1.57668 | 1.20053–1.86399 | 16/0/0 |
| DI | 10 | 16/16 | 10391875.5 | 10177583–12828208 | 1.10613 | 0.87987–1.31327 | 15/0/1 |
| DJ | 9 | 16/16 | 10359395.5 | 10166541–12400709 | 1.10428 | 0.91021–1.31518 | 13/0/3 |
| DK | 12 | 16/16 | 11336521 | 11217250–12494500 | 1.00543 | 0.90337–1.19061 | 9/0/7 |
| DL | 1 | 16/16 | 6884708.5 | 6770667–7602000 | 1.67350 | 1.48013–1.91408 | 16/0/0 |
| DM | 6 | 16/16 | 9848271 | 9724834–10827042 | 1.16241 | 1.06209–1.29313 | 16/0/0 |
| DN | 13 | 16/16 | 11400875.5 | 11287792–16790166 | 1.00569 | 0.67225–1.18823 | 11/0/5 |
| DO | 8 | 16/16 | 10104958.5 | 9971042–11320292 | 1.13632 | 1.02608–1.31542 | 16/0/0 |

## CPython 3.15.3

| Arm | Rank | Complete | Median ns | Range ns | Paired median | Ratio range | W/T/L |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Reference | — | 16/16 | 10935646 | 10812542–16268250 | — | — | — |
| DA | 3 | 16/16 | 6459666.5 | 6399292–6870958 | 1.69845 | 1.61227–2.38023 | 16/0/0 |
| DB | 2 | 16/16 | 6464979 | 6345041–7234500 | 1.69878 | 1.60450–2.35931 | 16/0/0 |
| DC | 11 | 16/16 | 10196041.5 | 10055208–11287375 | 1.07776 | 0.96409–1.59587 | 15/0/1 |
| DD | 14 | 16/16 | 11671729 | 11497708–13790584 | 0.93829 | 0.78909–1.38725 | 1/0/15 |
| DE | 4 | 16/16 | 6759542 | 6689167–6929084 | 1.61608 | 1.57307–2.40355 | 16/0/0 |
| DF | 7 | 16/16 | 9734813 | 9556208–10664542 | 1.12604 | 1.02627–1.62162 | 16/0/0 |
| DG | 15 | 16/16 | 11847604 | 11756666–12319583 | 0.92355 | 0.88830–1.36963 | 2/0/14 |
| DH | 5 | 16/16 | 6988916.5 | 6885667–7480166 | 1.55439 | 1.46704–2.34192 | 16/0/0 |
| DI | 10 | 16/16 | 10080583.5 | 9936791–11552083 | 1.08331 | 0.94433–1.56118 | 14/0/2 |
| DJ | 9 | 16/16 | 9994270.5 | 9845125–14159250 | 1.09716 | 0.76994–1.62928 | 14/0/2 |
| DK | 12 | 16/16 | 10893396 | 10809667–12714917 | 1.00003 | 0.85797–1.50001 | 8/0/8 |
| DL | 1 | 16/16 | 6414750 | 6342125–6969833 | 1.70893 | 1.56130–2.38768 | 16/0/0 |
| DM | 6 | 16/16 | 9351979 | 9219459–10874375 | 1.16928 | 1.00642–1.49602 | 16/0/0 |
| DN | 13 | 16/16 | 10931687.5 | 10834000–13346708 | 0.99909 | 0.89812–1.21890 | 8/0/8 |
| DO | 8 | 16/16 | 9820604 | 9554417–14227667 | 1.12139 | 0.83962–1.63482 | 15/0/1 |

## Qualification and failed calls

Every arm passed both synthetic probe runs and all scheduled calls in this stage.

These measurements cover a fixed repository on one arm64 Mac. The split prevents identical page contents from crossing panels, but documents can still share templates. The results do not predict a gain on other repositories.
