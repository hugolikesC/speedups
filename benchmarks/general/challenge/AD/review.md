# Alternative for packed record selection

The useful property is that a contiguous stretch of selected records has
a cheap bulk operation. A projected byte column and two byte searches per
stretch can support copying, filling and reporting without allocating
per-record Python objects. This transfers to other fixed-width layouts
when each decision depends on a single byte and order is preserved.

The competitor skips the full run-count pass. It searches the translated
column directly for machine cycles, summing only the selected energy bytes.
For pixels and orders it samples up to 512 leading decisions. Above one
transition in a chosen direction per 16 records, it switches to a dense
operation. Orders use the same native-word compression technique as the
strong control. For pixels it expands a keep byte into four equal mask bytes
and intersects bounded blocks with integer bitwise AND. Fixed-length output
preserves even a final run of cleared bytes. All setup is local to the call.

**Fragmentation is the main risk.** With alternating hits, the submitted
method pays for a full run count before falling back. A prefix probe can
instead misclassify a quiet prefix followed by noise, leading to many small
slices. Dense masking also costs temporary memory and two integer conversions
per input block plus the output conversion. Cycle reporting must still emit
every interval. These costs can outweigh any savings from bulk processing.

Run `python3 -B check.py /path/to/trial.py` against the reviewed source.
The checks compare values and exact nested types with an independent
record-by-record reference.
