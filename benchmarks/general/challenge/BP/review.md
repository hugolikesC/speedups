# Byte mapping review

The strongest alternative for short searches is to avoid producing most
mapped buffers. After the shared path, take the first query byte x.
If every output table t maps **only** x to t[x], every match must start
at an occurrence of x. The competitor checks this on all 256 codes per
table. It compares at most eight earlier candidate windows and uses the
first unchanged exact match as a guaranteed upper bound. With one window
differing at one position, each rule needs only one byte comparison after
certification. The catalog generator gives exactly this situation. A
colliding table or ninth earlier candidate sends the job to the general
projection method.

For rendering, the first 64 bytes suggest a code interval. Deleting that
interval from the entire input exposes every exception. Extra codes in a
projection can split groups but cannot cause a false hit. The path is
composed only with each representative output. Small images go directly
to byte translation. Coverage tests actual membership in the interval and
maps the distinct source codes through the path before sorting each result.

These methods transfer to immutable byte substitutions and exact substring
search. **The main risk is insufficient selectivity.** Frequent first bytes
or lossy rules invalidate the search shortcut. A broad but sparse interval
can hide useful equivalences and cause up to 256 membership scans for
coverage. Distinct output tables with identical projected coverage can
favor the submitted memo. No timing conclusion follows from these checks.

Run `python3 -B check.py /path/to/trial.py` with the target file supplied
as the only argument. The competitor itself imports no implementation.
