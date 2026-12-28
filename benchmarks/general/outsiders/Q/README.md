# Packing estimates by order batch

This application uses the `image` operation from trial Q. A warehouse groups orders into batches called waves. One input byte per unit identifies its packing format. A table gives the estimated handling seconds per unit for each of 256 formats. The report contains the mean seconds per unit for every wave in order, rounded to the nearest whole second with ties up. Return the initial report and one complete report after every assignment, including unchanged values.

The waves are nonempty and fixed. Each unit contributes independently. The calculation excludes setup time, shared tasks and interactions between successive orders.

## Two workloads

* **Ordinary.** Each of 16 waves has 24 to 71 order lines of one to four units. Units on a line share a format. A few formats are common across waves, with a long tail among 64 formats. Each of 20 observations samples a wave and then one unit, adjusting the estimate for that format by up to six seconds. Popular formats can recur. Wave lengths and format mixes vary, unlike fixed tile sizes and a repeating palette cycle.
* **Adverse.** A pilot uses eight formats. Each of 40 outlets submits one order of two to eight units. Adding a sleeve increases one estimate and simplifying an insert reduces another. There are just two edits to justify setup and both reports still cover every outlet.

## Specialist and checks

The specialist counts formats in each wave once and builds a list of affected waves for every format. For a wave of n units it stores the exact sum of seconds plus half of n rounded down. Integer division by n gives the display value. Each revision adds quantity times the change in seconds to the affected totals. Keeping the sums avoids accumulating rounding errors. The specialist replaces the affected bytes and saves an immutable report. The index is built inside each call without inspecting upcoming changes. Its entries cover every observed format and wave pair, even those never edited.

Run `python3 -B check.py path/to/trial.py` on a reviewed copy with Python 3.10 or newer. The checker recomputes every report from the raw units and compares all four methods, including saved replies and prefixes.
