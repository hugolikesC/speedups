# Planning museum displays in one batch

The solver uses the museum's fixed formulas and preserves request order. Source strings are inert.

Sort mounts and bays by height. As bays get taller, add eligible mounts to two totals for copy count and occupied width. Subtracting that width from the usable width times copies gives spare millimetres per bay. A single mount or bay needs one scan.

For n cases, a separation of k occurs in n minus k pairs. Summing those counts and distances gives comparison seconds directly.

The lamp changes by a fixed amount per program cycle. At each phase its readings before updates form an arithmetic progression. Its sum times illuminated hours, plus repeated ambient exposure, gives each shelf's additional lux-hours.

Inspection routes are disjoint cycles. The first query on each builds cumulative departure times. Whole laps and a prefix difference give elapsed seconds and the destination without replaying the walk.
