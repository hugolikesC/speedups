# Kit availability across six depots

A buyer compares 48 assembly kits made from 725 distinct parts. Each kit
uses 20 parts and shares five with each immediate neighbour. The buyer
checks three independent quantities per part for a repair, a pilot batch
and a full run. A quote gives the earliest hour when all required parts
can arrive. One missing component can block the whole kit.

## Stock and delivery rules

A depot first covers prior commitments. A negative balance absorbs new
receipts before stock becomes available to the buyer. For example, five
units on hand against eight commitments leave a deficit of three. A
delivery of seven then releases four. A depot under recount contributes
nothing until its on-hand count is restored.

Stock can come from multiple depots. Their current units reach the buyer
at hours 0, 2, 4, 8, 12 and 24. Their confirmed receipts become usable
at hours 30, 36, 42, 48, 60 and 72 respectively. Zero demand is ready
immediately. If the depots cannot supply the quantity by hour 72, the
answer is `None`. Quotes do not reserve stock, so the buyer cannot add
up two alternative offers as if both orders had been secured.

## Layout

`workload.cases(seed)["kit-availability"]` supplies the initial inputs,
question count, recursive calculation and frames. Each part has 21 input
slots and 21 questions. Add the offsets below to 21 times the part ID.

| Offsets | Inputs | Answers |
| --- | --- | --- |
| 0–5 | On hand or `None` during recount | Signed balance or `None` |
| 6–11 | Prior commitments | Cumulative capacity from current stock |
| 12–17 | Confirmed deliveries | Cumulative capacity including receipts |
| 18–20 | Three requested quantities | Earliest hours for the three options |

Numeric inputs are integers from zero to a billion. Kit `k` starts at
part `15*k`. Its three questions start at `15225 + 3*k`.

## Direct implementation

`special(initial, count, compute)` returns an object with an
`apply(edits, requests)` method. The first request for a part computes
all 21 answers. Binary search finds the first sufficient capacity for
each option. Before storing a kit quote, the specialist fills in every
part that kit uses. If a part has no cached answers, neither can the
kits that use it. Changing one input clears at most one part and two kit
blocks, even when the request is empty. Repeated edits to a cleared block
need only update stock. Storage scales with the catalogue. One short
request may still fill more fields than it uses.

## Checks

Run `python3 -B -bb check.py` with the Python 3.10+ standard library.
The 47 detailed comparisons and 16 follow-up reviews produce 111 frames,
including 16 silent updates. Both seeds reach all 15,225 inputs and 15,369
questions. Dependency paths range from one to 15 questions.

| Seed | Requests | Distinct question and frame pairs |
| --- | ---: | ---: |
| 1 | 11,698 | 52,853 |
| 2 | 11,698 | 52,951 |

The check compares each page with a fresh recursive evaluation. It also
rebuilds the final stock at each cutoff independently and requests every
question from a second instance after silent edits. The data are synthetic.
These counts describe coverage only.
