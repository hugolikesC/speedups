# Waiting for the postcard press

A shop has all artwork ready when the shift begins. One press prints four postcards per sheet. Batches run from smallest to largest, with the same increase in sheet count between batches. The seed selects the initial sheet count, that increase, setup seconds per batch and printing seconds per sheet.

For each batch, count the seconds until its own setup begins. Every earlier batch contributes its setup and printing time. Multiplying by the number of waiting postcards gives postcard-seconds. The inner loop visits each earlier batch once.

For example, take 5, 10 and 15 sheets with 10 seconds of setup and 2 seconds per sheet. The 20, 40 and 60 cards wait 0, 20 and 50 seconds respectively, totaling 3,800 postcard-seconds.

The model excludes breakdowns, overlapping setups, late arrivals and partial sheets. Large inputs describe mathematical schedules beyond practical press capacity.
