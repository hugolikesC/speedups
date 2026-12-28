# Printhead inspection reports

Target BY accepts batches of catalog indices. This application uses the
`notices` operation to turn printer diagnostics into report lines. Each
catalog entry contains five ASCII fragments naming the ink channel, nozzle
bank and outcome. Joining them with single spaces gives a line such as
“Channel 2 bank 5 faint”. Return one tuple of lines per inspection, keeping
every reading in acquisition order, including retries.

A batch here describes one device test. Its positions refer to different
physical banks even when every bank passes. Repetition can occur across
entire mixed reports. This differs from sending one notice to many recipients.

## Synthetic traffic

A local seeded generator selects eight to ten banks per channel. Both jobs
use the same catalog of six channels and four outcomes per bank.

- **Ordinary** models 128 full inspections. Each printer has four channels
  with probability three quarters and six otherwise. The test visits each
  bank once in channel order. Each reading has a one-in-200 chance of a
  fault, equally split among faint, streaked and blank.
- **Adverse** models 128 maintenance visits. Each checks one to five
  adjacent banks on one channel. Each attempt has an independent one-half
  chance of passing. A pass ends testing for that bank, as does a third
  attempt. These shorter, variable reports can offer little reuse.

These probabilities are assumptions for the synthetic cases. Test times,
serial numbers and per-reading side effects are outside the format.

## Specialist and checks

The specialist converts all catalog entries once, including unused ones.
It caches each rendered report under the complete tuple of indices. Equal
tuples can share immutable results. With K entries, N readings, B reports
and U readings across distinct reports, this takes K conversions, B cache
lookups and U indexed selections. Tuple hashing and equality can still
visit all N positions. Each distinct report adds a dictionary entry.
The cache lasts one call. Short, unique reports can cost more to cache
than to gather directly.

Run `python3 -B check.py /path/to/trial.py` with the inspected BY file
and Python 3.10 or later. Checks cover seeds 1 and 2, exact types, retained
answers, changed catalogs, empty and singleton batches, repeated mixed
rows and a single differing interior code.
