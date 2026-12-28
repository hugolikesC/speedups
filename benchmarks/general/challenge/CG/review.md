# When the catalog already specifies the hierarchy

The submitted approach can reuse work across independent byte projections
when a parent output preserves every selection and value decision needed by
a child. This is useful for irregular catalogs whose relationships must be
discovered. A lossy mapping can erase the benefit.

The competitor uses the supplied structure directly. For alarms, the next
threshold only needs the previous excess stream and the difference between
thresholds. Sorting distinct thresholds and restoring their original order
also handles duplicates. For graphics and printing, filter original codes by
layer or line once. Compile material filters and station command exclusions
once per job. Children still know the original codes, even when a palette
index or program number merges distinct inputs.

**The main risk is paying to discover containment that the catalog already
guarantees.** For N input bytes in the supplied four-line print jobs, the
competitor scans 4N bytes to select lines, N to translate programs and 12N
for finishing commands. Those 17N logical input bytes are independent of
program aliases. Separate scans for all 52 fields read 52N. The submitted
method can save the extra N for program translation when aliases agree,
or save more with nested station filters. Conflicting aliases can force
repeated scans of the original input. The supplied graphics shape costs the
competitor 16N logical input bytes. These counts exclude table construction,
temporary storage and output writes. They do not establish elapsed speed.

Run `python3 -B check.py /path/to/trial.py` with the submitted module.
