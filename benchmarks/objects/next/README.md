# Faster strings in flat UTF-8 JSON

[Short report](SUMMARY.md) · [All eight methods](RESULTS.md) · [18 fresh processes](repeat/RESULTS.md) · [Allocation traces](space/README.md)

On 2,904 new dictionaries, [Joint](../joint/README.md) took less time than direct orjson in all 18 processes on freshly decoded data. The median ratio was 1.466× for encoding alone and 1.113× with a common decoding step. Compared with version 0.16 of this package the ratios were 1.078× and 1.023×. One original eight-pass measurement gave 2.137× against orjson, with large variation on the ledger and publication streams. The repeat used fresh inputs and different timing boundaries. It is a more useful guide to similar applications.

Joint combines direct copies of long unescaped string prefixes with bulk scanning, table-based escaping and up to 64 KiB of retained scratch. [Strings](../strings/README.md) skips buffer retention and actually won seven of ten new streams against Joint. The [selection rule](CHOICE.md) fixed Joint before those cases were opened. See the [original plan](PLAN.md) and [resumption note](RESUMPTION.md).

## Data

- [Five new applications](sealed/README.md) tested two seeds each. All comparisons used the same input values and required the exact same complete replies.
- Four [document exports](documents/README.md) used 49 files from the public repository. The generators were public before selection.
- The [scale test](scale/scale.py) covered 24 combinations of lengths, alphabets, field counts and escapes. Starting a long field with an escape can force the suffix through temporary storage.
- The [memory results for 3.13](space/PY313.md) and [3.15](space/PY315.md) separate live inputs, scratch and returned bytes.

## Reproduce

Run from this directory in a complete checkout with Python 3.10 or newer. No compiler or third-party library is needed to check the recordings and regenerate tables.

~~~sh
python3 -B tables.py
python3 -B repeat/tables.py
python3 -I -B -S documents/check.py
python3 -I -B -S sealed/check.py
python3 -I -B -S scale/check.py
python3 -I -B -S space/check.py space/py313.json
~~~

To exercise the extensions use a trusted C11 compiler and regular GIL-enabled CPython with headers on macOS or Linux. Use an isolated CPython 3.13 environment for the direct library comparisons. The machine used for the measurements was an arm64 Mac.

~~~sh
python3 -I -B -S -bb writers.py
python3 -m pip install orjson==3.13.0 ujson==5.13.0
python3 -B compare.py --replay development.json sealed.json documents.json scale.json
PYTHONHASHSEED=280173 python3 -B compare.py --measure sealed --out local.json
python3 -B repeat/paired.py --measure repeat-local.json
python3 -B repeat/paired.py --verify repeat-local.json
~~~

Use fresh output names. See [the checked API](../../../docs/fastobjects.md) for the narrower input contract and [the separate repeat protocol](repeat/PLAN.md) for timing boundaries.
