# Reuse across fresh record batches

[The fixtures](cases.py) expose `cases(seed)` for an integer seed. Each tuple contains a name, a pure conversion, a zero-argument list factory and an optional key function. Every factory call restarts its own pseudorandom stream. Use a fresh batch per method so previous hashing and object identity do not favor one method.

| Conversion | Input and output | Reuse opportunity |
|---|---|---|
| `k-opening-hours` | 480 weekly schedules become integer masks with one bit per quarter hour, starting on Monday. | Branches often follow the same weekly plan. Local variations introduce new strings. |
| `k-parcel-rates` | 576 order dictionaries become a pair of price in cents and service index, or `None` when no service qualifies. | Different order IDs and package shapes can have the same quote. Computing the key still costs work. |
| `k-packet-index` | 3,072 instrument packets become tuples of sequence number, temperature in centidegrees and battery millivolts. | The eight-byte header is cheap to read. A dictionary keyed by the full 1,032 bytes also hashes the waveform. Only 57 packets are retransmissions. |

The parcel projection keeps zone, delivery deadline and billable weight. It rounds the greater of actual and dimensional weight up to half kilograms, using 5,000 cubic centimetres per kilogram. Those three fields determine service eligibility and price. Equal prices favor the lowest service index. A cached `None` is a valid answer. The rates are illustrative.

Run the checks with Python 3.10 or newer and the standard library.

```sh
python3 -B check.py
```

The checks compare direct evaluation and dictionary reuse on separate batches, inspect fresh object identities, test billing boundaries and verify the calendar and packet conversions independently. Repeating a seed after another seed must reproduce the same digest. The checks make no timing assumption.
