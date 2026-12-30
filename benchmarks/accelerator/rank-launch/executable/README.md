# Sortfile

Build once with the Python interpreter whose Unicode case folding you want and an installed Rust compiler. Choose a directory without an existing executable. Supply the independent Python specification as `REFERENCE` for the optional tests.

```sh
python3 -IBS build.py --out bin
python3 -IBS check.py --binary bin/sortfile --oracle "$REFERENCE"
bin/sortfile 20 records.tsv > first.tsv
bin/sortfile --eager all records.tsv > ordered.tsv
```

Use trusted local UTF-8 files that fit in memory. Each row has three tab-separated fields and ends with LF. Supply a canonical signed 64-bit decimal integer, a compact JSON array of two scalar strings and a printable ASCII identifier of 1–40 bytes. A nonnegative decimal limit keeps that many rows. Use `all` for the full result.

Both modes check each row and emit the selected original bytes in order by integer, then by the case-folded first string. Input position breaks remaining ties. The second string and identifier have no effect on order.

The default keeps all rows tied with the cutoff integer, orders the surviving integers and folds only tied groups reaching the answer. It can select a prefix within the final group. The `--eager` control folds every first string and fully sorts the same records. A single large tie offers no savings in folding work.

The build embeds the host Python’s case-folding changes across all Unicode scalars. A different Unicode version may change the output. The command uses Rust’s standard library and runs without Python. The macOS build targets version 13 or later and carries an ad hoc signature. It has no Apple notarization.
