# How much faster is the first answer after installation?

Consider a small program that cleans one catalogue and exits. A tenfold improvement in the cleaning loop can sound decisive. The person waiting for a file also pays to start Python, read the records, import the library and load its machine code. We measured both parts of that experience with a prebuilt wheel. On a catalogue of 65,536 labels drawn from 128 distinct values, a new Python process returned the complete cleaned tuple in about 50 or 46 milliseconds. Running the direct expression took about 75 or 76 milliseconds. The ratios were **1.52× and 1.65×**.

Those pairs refer to CPython 3.13.18 and 3.15.3 on the same Apple Silicon Mac, in that order. Each result is a median of eight observations. The bundled version beat the designated direct control in every paired observation at this size on both builds. The portable Python version also saved time, finishing in 58.02 and 55.34 milliseconds. For this job the binary improved on a solution that already paid for itself without native code.

## Where the time went

Each label needs Unicode normalization, case folding and whitespace cleanup. The direct method applies the function to every item. The other methods can share work between equal plain values within the current call. They still have to recognize the repetition and construct every position of the answer. No example batch or saved decision was available.

We also started a clock inside each worker after its input was ready. From the beginning of the import or direct operation through the complete result, direct took 32.79 and 33.23 milliseconds. The bundled method took 2.93 and 3.08. That gives **11.21× and 10.80×** for this narrower interval. Both readings come from the same executions. Starting Python and preparing the labels take time even if the transformation itself becomes nearly free. The larger ratio is useful to someone with data already in memory. For a short command launched from a shell, the smaller ratio is closer to the experience.

## A second application shows the cost of a miss

A shipping report spans eight frames of changing zone rates. At 262,144 positions with repeated parcels and occasional edits, the bundled implementation reduced launch time through the final answer from 91.06 to 68.79 milliseconds and from 78.88 to 63.72. With unique parcels and every rate changing, it increased those times from 86.37 to 96.60 and from 76.62 to 87.08. The extra cost was roughly 12% and 14%. Repetition and edit frequency changed together. This test cannot assign the loss to either one alone.

A separate test asked whether compiling locally made sense for a single report. With 16,384 repeated shipping positions, building the extension, loading it and producing the reply took 346.81 and 354.98 milliseconds from launch. The prebuilt route took 38.00 and 38.39. The ratios of 9.13× and 9.25× compare two ways of obtaining native code. A caller who already saved a compiled extension avoids that repeated build too.

## How to use the evidence

The [plan](PLAN.md) fixes the input sizes, ordering and checks. Across the two interpreters, 1,680 fresh processes supplied the measurements. A second direct control gives a sense of variation. For the repeated catalogue, the median absolute gap between direct controls was 6.78 and 4.92 milliseconds. That is small beside observed savings here. It matters for much closer comparisons at other sizes. The worker signalled completion while holding the entire reply. Only then did it check every answer. No observation paid for downloading, installing or precompiling a wheel. Operating system caches could already be warm.

Start with the [complete tables](RESULTS.md), including the reversals at larger sizes. Then [run a local comparison](../../../examples/first/README.md) with a representative batch and a second one with few repeats. A real decision depends on which costs you actually pay and how often either kind of input arrives.
