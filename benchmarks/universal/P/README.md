# Three batches of local work

With Python 3.10 or later, run `python3 -B check.py` from this directory. Only the standard library is needed. The checks compare direct calls and dictionary reuse with independent per-seat billing, minute-by-minute scheduling and text parsing.

`cases(seed)` in [cases.py](cases.py) takes an integer seed. It yields three tuples of a name, a pure function, a fresh list factory and an optional key function. Call the factory again for each run. Equal keys permit sharing an immutable answer, including `None`.

| Batch | Input and result | Reuse tradeoff |
|---|---|---|
| `p-billing` | 2,400 mutable account records. Return a subtotal, tax and total in cents, or `None` during a trial. | The projection drops the account ID. Common subscriptions share terms. Prorated and metered rows often pay for a lookup without a hit. |
| `p-dock-slot` | 64 delivery requests against five loading docks. Return the first start minute meeting the deadline, or `None`. | Sixteen requests repeat. Hashing a nested calendar can take longer than scanning the first few openings. |
| `p-stock-card` | 2,048 ASCII product rows from 16 branches. Normalize the code, title, pack count, total grams and labels. Retired products return `None`. | Each branch carries 96 common and 32 local products. The first branch has no repeats. Reuse becomes apparent across branches. |

Billing uses a 30-day month, tiered seat prices, a usage surcharge and a tax rate in basis points. Both proration and tax round half up. Dock requests are separate availability queries and never reserve a slot. Each factory recreates all records locally, including new copies of repeated byte strings and nested calendar tuples. No result cache survives a run.
