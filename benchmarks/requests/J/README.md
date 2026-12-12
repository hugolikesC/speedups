# Nested catalogue quotes

Two pricing desks answer requests as their catalogues change. A venue usually
edits one item while many customers view the same menu. A packaging buyer
loads fresh vendor sheets and quotes a changing list of carton sizes.
Across seeds 1 and 2, revisiting a question returned the same price or
availability result 95.5% of the time for catering and 4.6% for dispatch.

Use Python 3.10 or later with the standard library.

```sh
python3 -B -bb check.py
```

`workload.cases(seed)` returns both cases. Each value is a tuple of
`(initial, count, compute, frames)`. Replace the indicated input slots before
answering each frame's ordered requests, including repeats. Edits persist
through frames with no requests. For question `q`, call `compute(q, read, ask)` with access
to the current inputs and lower-numbered questions. A quote is integer
cents or `None` for unavailable. A zero price is valid.

## Venue catering board

`j-catering-board` has 432 inputs, 288 questions and 112 frames over 14 days.

| Question IDs | Quote |
| --- | --- |
| 0–95 | 48 preferred offers followed by their backups. A stocked offer uses its local override when present, otherwise its list price. |
| 96–143 | 16 mains, 16 sides and 16 drinks. Consult a backup only if the preferred offer is unavailable and substitution is approved. |
| 144–191 | Three rotating menus pair each main with a side and drink. A missing component makes the meal unavailable. |
| 192–287 | Packages of 12 and 8 portions or 30 and 20 portions of two different meals. A fixed advertised price applies only when both meals are available. |

Input slots 0–287 hold triples of list price, local override and stock flag.
Slots 288–335 hold substitution approvals and 336–431 hold package prices.
A missing override means that the regular price applies.

Each day a featured item gets a local override. Its backup changes price
while the preferred offer is available. A stockout makes the approval
decision relevant. A restock and list revision occur under the override.
Overnight expiry has no readers until the next board opens. Sales desks
request whole boards, smaller pages, individual prices and repeat quotes.
Advertised prices can be higher or lower than the component total.

## Dispatch packs

`j-dispatch-packs` has 515 inputs, 576 questions and 90 daily frames.

| Question IDs | Quote |
| --- | --- |
| 0–95 | Cheapest available vendor bid for a carton, liner or seal in one of 32 sizes. Apply each vendor's discount in basis points and round half up to cents. |
| 96–191 | Assemble a pack for 35 cents plus one carton and one, two or three liners. The highest grade needs two seals. The others need one. |
| 192–383 | A buyer may require a factory pack or permit the cheaper available option between factory and local assembly. |
| 384–575 | Extended order price. At 100 units or more, deduct 5% and round the resulting total half up to cents. Delivery costs 1,250 cents when the discounted amount is positive and below 30,000 cents. Pickup is free. |

Slots 0–287 hold three bids per part, 288–290 hold vendor discount rates,
and 291–386 hold factory quotes. A missing bid means no supply. The 64
quantities at 387–450 and approvals at 451–514 list pickup before delivery.

Two of three vendors refresh their sheets each day after the first, along
with all factory prices. Trade terms change every fifth day. The pickup
and delivery desks have separate enquiries for 12–16 sizes. Each enquiry
shares quantity and approval across the three grades. A day replaces
336–355 inputs after the initial snapshot. Replacements may equal old values.

## What the checks establish

The checker independently rebuilds the two price books, including exact
rational discounts. It also traverses the nested requests with a fresh memo
each frame, then checks every remaining question. The traversal validates
indices, scalar types and call depths. Additional fixtures exercise hidden
price edits, zero prices, expired approvals, rounding ties and delivery fees.

| Case | Seed | Requests | Reached | Equal on revisit | Changed dependencies with equal answer |
| --- | ---: | ---: | ---: | ---: | ---: |
| Catering | 1 | 5,026 | 17,990 | 16,951 / 17,736 | 3 |
| Catering | 2 | 5,026 | 18,002 | 16,946 / 17,751 | 1 |
| Dispatch | 1 | 7,560 | 22,184 | 1,025 / 21,608 | 335 |
| Dispatch | 2 | 7,416 | 21,728 | 957 / 21,152 | 300 |

Reached counts each requested question and its nested dependencies once
per frame. A revisit compares an answer with its previous demanded visit,
even if intervening frames skipped it. Equal answers can involve different
input slots or child questions. For example, revoking assembly permission
can leave a cheaper factory quote unchanged while removing a dependency.
The counts describe opportunities for reuse. They do not predict runtime.

The catalogues are synthetic. Quoting consumes no inventory. Available
offers cover the requested volume. Prices exclude taxes and other fees.
