# Can the first job cover the cost of installing a wheel?

A program that runs once has a tough budget. Downloading a faster package, setting up an environment and loading an extension all happen before the user sees the answer. We started with the package already on disk, ready to install. Under that favorable assumption **neither of the two accelerated methods beat the direct expression in any of 80 paired comparisons**. The calculation could still be useful to someone who already has the package.

## A clean start for every method

We ran the [registered experiment](PLAN.md) on one Apple Silicon Mac with CPython 3.13.18 and 3.15.3. The two builds together used 200 new virtual environments, 160 real offline installations and 400 application launches. Across five seeds the order changed so each method had each position once for a given size, shape and build. There was no package warm-up. The second launch used another interpreter in the same environment.

The job was to canonicalize a catalogue. Every line included its own record identifier. We removed the tab and identifier, applied Unicode normalization, folded case and cleaned up whitespace. Some files had one label per line with no repeats. Others contained many copies of the same few labels. Sharing a final answer is legal because its value depends only on the label. We checked the type, order and value of every output against an independent answer.

The simplest option ran a direct nested map in an empty environment. Two other controls installed the wheel first. One ran the same expression and the other used a dictionary to process each different label just once. The remaining options installed the wheel and used the portable or native two-stage method. The clock for the main question included pip installation where needed and one complete launch up to the ready signal. It assumed an available environment and installer. Download time was outside the study.

## Where the time went

The larger shared file contained 131,072 records with 128 different labels. Direct evaluation in the empty environment took 148.68 and 145.70 milliseconds by median, in version order. Adding the installation to the portable solution gave 460.96 and 455.86 milliseconds. The corresponding native totals were 478.09 and 476.81 milliseconds. We added the costs in each observation before finding its median. The [tables](RESULTS.md) also show the totals when creating each environment and bootstrapping pip where needed. The native option then took about 1.97 and 1.91 seconds.

The smaller job had 256 rows. Its direct median with shared labels was 42.34 or 34.95 milliseconds, too little to absorb a whole installation. Even a large job can be a poor fit. On large files with unique labels the direct medians were 155.76 and 150.99 milliseconds. Installation plus first use of the native method took 610.80 and 577.44 milliseconds. Skipping repeated work cannot repay setup when there is no repeated work to skip.

## What changes once installation is paid

For the larger shared file, compare only the first launches after installation. Direct took 159.22 and 154.10 milliseconds. Portable took 107.23 and 86.76. Native took 118.72 and 108.40. A plain dictionary reached 91.47 and 87.89. On the next launch the native method reached 82.59 and 81.92 milliseconds, ahead of the dictionary medians of 87.47 and 85.07. These are different questions. A second launch can benefit from what the first one left behind. A fresh environment can still share operating system caches. The comparison tells us little about a cold disk or a reboot.

For a one-off script, start by comparing direct evaluation with a new dictionary. For a longer-lived environment, include the expected number of uses and the cost of keeping the package available. The [follow-up with local files](../no-install/SUMMARY.md) asks how much of the delay can be removed without any installation at all. It times every route again, including the direct calculation.
