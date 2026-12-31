# How much can one program save on the first run?

A calibration bench recorded a voltage and a measurement error for each of 32,768 readings. One report asked for 3,072 totals. Each request picked a time window and a voltage band. The answers had to count the readings in both ranges and add up their errors. Repeating the scan separately for every question took almost four seconds in our second Python run. A compiled program returned all the answers in 11.56 milliseconds.

That is the source of a 344.6× result in this study. It was the largest ratio against the direct Python command. A better Python algorithm finished in 78.02 milliseconds on the same file, shrinking the gap to about 6.75×. And in the first pass a different option in the very same compiled program beat the automatic choice, 10.99 milliseconds to 15.60.

## Put all the questions on the table

Suppose two inspectors need the total error below 10 volts and below 12 volts for the same hours. Order readings by voltage and visit them once. At each threshold, a data structure indexed by time can supply the running count and weight in the requested hours. Subtract the first answer from the second to isolate the band starting at 10 and ending just below 12. This also works when errors have different signs.

Many other jobs have this shape. In a document, distinct windows may include the same occurrences of a search term. For a route planner, a cycle may let many starting points share the same set of destinations. For a range of measurements, interior blocks can supply the minimum and maximum even when the two ends move. Each strategy needs some preparation. A single narrow window can be cheaper to scan immediately.

## Start the clock before the child process

We compared nine ways to answer each file. One executable could choose its own method or run one of six explicit alternatives. A direct Python program and a second Python program using a fixed method per family completed the field. All read the same binary input. We timed process creation, reading, deciding what to do, preparing data structures, answering, writing the full output and exiting. The parent then compared every byte with a separate reference.

There were 48 synthetic applications, each at three sizes. We knew 24 of the generators during development. We froze the selection rule before inspecting the 24 additional generators. The two passes repeated the same 144 files, reversing job order and the order inside each block of nine methods. Five repetitions gave 12,960 launches. We kept the first observation in every cell.

## Read the comparison both ways

Across the 144 jobs, automatic selection beat both Python commands on every job median in each pass. Dividing sums of medians gave 15.10× and 13.10× against the direct command. The stronger Python comparison gave 5.52× and 4.99×. The second result is more useful for someone who already shares work across requests. Both numbers include interpreter startup.

On the 72 jobs from new applications, the ratio against the stronger Python program was 5.51× in the first pass and 5.05× in the second. Neither pass met the broad target there.

Against a direct compiled implementation, the ratios fell to 1.36× and 1.33×. A fixed alternative labeled 5 took less total time than automatic selection in both passes. Picking the fastest competitor separately for each file gave automatic selection 20 wins and 124 losses in each pass. This last comparison grants the competitor information that only becomes available after timing.

Our broad target required a twofold advantage in all four families against the strongest fixed alternative for each. The program missed it. These results describe one Apple Silicon computer. Building or installing the commands, converting an existing file and starting the parent timer were outside the measurements. Files and executable pages could already be in memory.

[See the complete tables](RESULTS.md) or [try the four operations](README.md).
