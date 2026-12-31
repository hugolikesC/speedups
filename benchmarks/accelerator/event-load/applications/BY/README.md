# Overnight orchard water demand

An orchard cooperative tracks how long its supply line carries each flow in litres per minute. Controllers start in one of three four-hour windows. Each rotates through two to four blocks for two to four passes, letting soil absorb water between pulses. Each block has 5 to 18 rows drawing 4, 5, 6 or 8 litres per minute per row.

Pulses last 8 to 12 minutes. Each final pulse has a one-in-four chance of early closure. A negative record cancels the unused tail. The log keeps up to 200,000 records in controller order and ignores pressure losses.

The horizon counts up to 10¹⁵ equally spaced samples across 12 hours. Each boundary rounds up to the first sample at or after it. Coarse sampling can miss short pulses. The dense reference needs one counter per tick and is for small grids only.

Run `python3 -IBS -bb check.py` to verify the model.
