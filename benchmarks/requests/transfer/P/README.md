# Checkout field visibility

A fulfillment operator reviews a batch order for twelve recipients. The
editor follows the primary selection. A sidebar shows delivery and gift
badges, and an order review can request every recipient's fields. Typing a
reference updates the draft without changing visibility. A saved address
can refresh in the background while another card is open.

Run `python3 -B check.py` with Python 3.10 or later. The example below
uses the specialized evaluator.

```python
from workload import cases, special

initial, count, compute, frames = cases(1)["checkout-visibility"]
editor = special(initial, count, compute)
for edits, requests in frames:
    answers = editor.apply(edits, requests)
```

## Schema

Slot 0 is the primary recipient index from 0 to 11, or `None` on the
overview. Recipient `r` has eight settings starting at input `1 + 8*r`.

| Offset | Setting |
| ---: | --- |
| 0 | Delivery method, one of `ship`, `pickup`, `email` |
| 1 | Use a saved address |
| 2 | Address template, one of `short`, `region`, `customs` |
| 3 | Workplace address |
| 4 | Alternate collector |
| 5 | Gift selected |
| 6 | Schedule for later |
| 7 | Gift message string or `None` |

Switches are integer 0 or 1. Three more strings per recipient start at
`97 + 3*r` and store the order reference, display label and staff memo.
Strings are limited to 2,048 characters.

Each recipient has 16 visibility questions starting at `16*r`. In order
they cover shipping, pickup, email, physical packaging, saved address,
manual address, region, customs, organization, alternate collector, gift
message, gift wrap, message preview, dispatch date, pickup appointment
and email time. Question 192 returns the primary index or `None`.
Questions 193–208 select the same controls for that recipient. Visibility
answers are integer flags. Closing the editor sets 193–208 to zero. Each
recipient's own questions still use that recipient's settings.

## Two evaluation paths

The callback asks lower-numbered questions, skipping irrelevant branches.
For example, the text of a gift message affects its preview only while
the gift switch is on. The specialist stores current inputs and answers
in a dictionary and a flat list respectively. It updates one row per
affected recipient, then refreshes the selected row if needed. It handles
empty pages immediately and gathers arbitrary ordered requests with
`itemgetter`, including duplicates. This shortcut depends on the fixed
schema and requires updating the formulas when the form changes.

The checker compares against a fresh recursive memo each frame. Each
seed has 144 frames, 3,744 requests, 5,373 distinct frame and question
pairs and peak depth four. Twelve frames apply edits without a paint.
In 93 of the 132 nonempty pages, at least one value changed and none
of the changed slots were read by that page. Extra checks cover all 209
questions after every edit and 864 combinations of form controls. Those
probes are excluded from the counts. These synthetic rules cover only
visibility and omit field validation, pricing and shipping eligibility.
