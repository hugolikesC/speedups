# Counting the rebuilds a bicycle shop could quote

A bicycle shop wants to compare all compatible ways to replace a rear drivetrain. Start with a work order, find a body that fits the hub and a cassette that fits the body. The rear derailleur must handle the cassette’s largest sprocket. A shifter has to match the derailleur, and a cable kit needs enough housing for this bicycle.

The [synthetic catalogue](new/R/README.md) has 29,355 rows across six tables. Choosing one row from each without checking compatibility gives over six sextillion combinations. Checking compatibility leaves 111,006,376,396,045,517,926. The requested report has five rows, one for each hub family. It gives the number of compatible quotes and their total price in cents. The price includes the parts, labour and housing actually required.

The selected Python method returned those five rows in 11.10 milliseconds on one pass and 11.52 on another. Each time it started from ordinary tuples and built its own temporary summaries. It did not visit each potential quote. The count describes the answer. Treating that count as a measured speedup would be a mistake.

## How the calculation works

For each type of cable kit, the housing length determines which orders can use it. Sort by length and keep cumulative counts and costs. A single lookup can now find the total for every kit long enough for an order. For an exact fit, such as a shifter matching a derailleur, group options by the required key.

The calculation moves from each branch toward the work order. Once a particular order is fixed, the choice of cable kit is independent of the choice of a compatible drivetrain. The formula prices installation by multiplying the order’s labour rate by the sum of fitting times. Several terms therefore use the same compatibility tests and intermediate quantities. Sharing those results avoids repeating work across terms.

A separate [drivetrain check](bikes.py) groups parts by interface and explicitly visits compatible combinations of those groups. It tests cable lengths directly. Each subtotal gets multiplied by the number of compatible choices in the other groups. This check reproduced every count and price in the large example. It was separate from the timed runs.

The method needs a tree of binary field comparisons. A new row can depend on one previous row. If an extra rule ties the cable length to a particular shifter as well as the work order, the two branches no longer separate in this way.

## What held up on other applications

We screened 24 solvers on 24 known applications. Before opening a second set, we fixed the selected method, its closest rival and the [measurement rules](README.md). The second set contained 24 new applications, each run at three sizes. All the jobs used exact integer arithmetic. Both the selected method and the reference could skip entire sets of combinations.

The selected solver was 6.86× and 7.25× as fast overall as a reference that computed each distributed term separately. It won all 48 medium and large comparisons on each pass. The strongest development rival came much closer, taking just 2.4% and 3.9% more time in aggregate. That rival won more individual comparisons in each pass.

Small jobs tell a different story. With four as the generator size, the selected method won only 9 of 24 comparisons with the reference on the first pass and 11 on the second. The sums of medians were close. In ten cases on the first pass and nine on the second, the selected method took more than 10% longer. Our twofold target across all sizes was missed.

## What the timing leaves out

The [6,720 calls](RESULTS.md) include planning and producing all sorted groups. They exclude starting Python, loading code, creating tables and checking answers. The two passes used different Python versions and reversed the order on one Apple Silicon Mac. Data and code may be warm. An existing index or a formula written for only one application could change the comparison.
