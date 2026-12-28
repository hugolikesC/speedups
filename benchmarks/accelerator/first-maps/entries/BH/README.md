# Museum photograph archive keys

A collection can have several photographs of one object, taken under
different lighting, from different angles or on successive takes. A
catalogue export gives the accession, lighting, view and take in that
order. The archive groups photographs under a key with one level per
field. For example, the record

    TX.1999.0045|Cross Polarized|Corner Detail|#08

becomes

    tx-1999-0045/cross-polarized/corner-detail/t08

The accession contains a two-letter collection code, a four-digit year
and a four-digit serial. The two descriptions contain ASCII letters and
single spaces. Only the accession uses dots, only field separators use
vertical bars, and only the take starts with a number sign. The key
retains leading zeros. These rules apply to the supplied record format.
Free text with embedded separators would need a different parser.

## Generation

The synthetic records use integer arithmetic and fixed vocabularies.
The serial advances by an odd stride modulo 8192. That stride is coprime
to 8192, so all serials differ throughout a full batch. The higher digits
of the same sequence select the year, view, lighting, take and collection.
No ordering property is needed to convert a batch.

## First batch

The single-record conversion lowercases the bytes and replaces the four
kinds of punctuation and spacing. Every change consumes one byte and
produces one byte. None of the replacements introduces a character that
a later step needs to change. This makes one translation table sufficient
for all stages. The batch function builds it inside the call and passes
it to the built-in bytes translation method for each record. Empty and
singleton batches skip table construction.

For at least 256 records, two short windows check whether repeats might
justify a dictionary. A uniform sample requires a full count before a
single answer can be repeated. If at least four of the 32 sampled entries
repeat, the function collects the actual keys. When at most half the
records are distinct, it translates each key once and looks up the
answers in original order. The sample never determines a record's value.

For fixed record lengths the direct translation path takes linear work
and constant extra space beyond the result. The dictionary path adds
storage proportional to the number of distinct records and assumes
ordinary hash costs. A misleading sample can cause unnecessary hashing
or miss useful repeats. Small batches can also cost more in setup than
they save in substitutions.

Run `python3 -B -bb check.py` to compare both paths with a field-by-field
parser, including mixed batches, misleading samples and full sets of
8192 records.
