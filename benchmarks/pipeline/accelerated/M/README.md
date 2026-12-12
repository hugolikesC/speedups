# Optical plate reader reports

A laboratory workstation receives complete snapshots from an optical reader
with a temperature-controlled sample plate. The two feeds illustrate different
costs of producing the same wire format. Each reply contains all the
`[name, value]` pairs in Python string order by name, as compact ASCII JSON
with a single trailing newline.

`stream.cases(seed)` returns a dictionary of `(names, frames, writer_factory)`
tuples. Create a writer with `writer_factory(names)` and call
`writer.encode(values)` on each snapshot. The result is immutable bytes.
Names are fixed, distinct Python strings. Every input tuple is in the original
name order. Both writers accept 4 to 800 labels, exact built-in integers from
−10¹⁸ through 10¹⁸ and strings up to 2,048 code points where allowed. Booleans
and floats are outside the schema.

## Difference spectrum

Each of 128 exposures reports 192 signed integer differences in microabsorbance
units, at wavelengths from 400 to 782 nm in 2 nm steps. The synthetic signal
combines a rising negative feature, a decaying positive feature, detector
offsets and noise. Only integers occur in the value tuple. On seeds 1 and 2
about 99% of readings differ from the preceding exposure.

The writer escapes the labels once, doubles any literal percent signs and
builds one text format string. For an exact integer, its decimal string is
already the required JSON number. The wavelength order matches the requested
sort order, so each call formats the original tuple and encodes the resulting
ASCII text. Other label orders use a fixed permutation.

## Plate temperature

The second feed covers 96 probes in 12 columns on a calibration plate. Column
setpoints run from −12 to +32 °C. Each reading is a signed integer in
hundredths of a degree Celsius, a status string or `None` for a missing
reading. The writer accepts arbitrary strings, including text that resembles
a number or a JSON literal.

A packet refreshes one column of eight wells. The 150 polls span ten complete
sweeps, including warmup, a loose probe, occasional checksum errors and polls
without a new packet. Around 3.3% of readings change between polls on seeds
1 and 2. Acquisition follows columns while the sorted display follows rows.

The writer maps each input position to a sorted output position and a fixed
escaped prefix. It keeps one previous tuple, the current encoded fragments
and the last reply. Equal snapshots reuse that reply. Otherwise it compares
the complete tuples field by field, replaces changed fragments and joins the
entire document. This also works when several columns change at once or a
prior reading returns. Comparisons still cost work, and every changed reply
requires copying the complete output.

## Check

Run `python3 -B -bb check.py` with Python 3.10 or newer. It compares the full
bytes with `json.dumps` on seeds 1 and 2 in both directions, interleaves
independent writers and checks retained replies. Extra cases cover arbitrary
label order, format characters, control characters, Unicode escapes, integer
bounds, changes of type and both schema widths.

These are synthetic instrument feeds. The signals illustrate changing data
and carry no calibration or measurement guarantees. The reported fractions
describe the inputs only.
