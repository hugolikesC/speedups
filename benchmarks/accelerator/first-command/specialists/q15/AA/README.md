# Hotel linen stocks and laundry charges

The roster starts on Monday and repeats every seven days. For a positive duration, dividing the final day’s zero-based index by seven gives the number of completed weeks and its weekday. Each weekday occurs once per completed week and once more if reached in the final week.

The first Monday truck takes the supplied bins. Subsequent Mondays collect both weekend batches. Tuesday through Friday collect the previous day’s exchanges. These pickups share prices, so their quantities can be combined before applying the rates. Saturday charges its own prices for Friday’s batch.

The final bins and laundry stock follow from the last pickup and subsequent exchanges. Subtracting both from each size’s conserved stock gives clean inventory. Zero days preserve the opening state.

This uses constant work and space for the fixed roster. Changes to pickup days, weekday rates or stock conservation require new formulas.
