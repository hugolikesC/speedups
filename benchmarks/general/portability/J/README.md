# Resolving price cards across store departments

An online store combines price lists from small departments. Each department assigns its own four-digit item numbers. The storefront prints a six-digit code by putting the two-digit department number first. Code 271042 refers to item 1042 in department 27. Another department can sell an unrelated product numbered 1042.

Each row is a tuple of four integers in this order.

| Field | Meaning |
| --- | --- |
| Department | 10 through 99 |
| Local item | 0 through 9999, including leading zeroes on a printed card |
| Unit price | Positive integer cents |
| Price source | 1 for an active promotion, 0 for the regular sheet |

The input already contains eligible offers in precedence order. For every requested code, return the zero-based index of the first matching row or −1 if absent. A later lower price cannot override an earlier match. Preserve repeated requests and their order. The caller can use each index to retrieve both the price and its source.

## Generated jobs

`cases(seed)` builds one snapshot for both jobs. Each of 48 departments supplies 14–22 regular items and 2–5 promotional rows ahead of the corresponding regular entries. The generator reserves a retired item number per department. It uses a local seeded random stream and constructs full codes only for the product cards being requested.

- **Ordinary** covers eight department pages of five cards apiece, including two stale cards. A sixth slot on each page rotates through three featured items.
- **Adverse** revisits an old gift guide with one distinct card from each department. Half the items have left the catalogue. These requests span the whole store with no repeated codes.

## Baseline and checks

`project` combines the two raw number fields. `special` splits the whole request batch into department and item numbers, then scans the snapshot once. It builds a fresh item index for each requested department. Keeping the first index for each item preserves precedence even when a department recurs in separate runs. All setup occurs inside the call. The method uses space for the decoded requests and distinct items in the selected departments. It still scans the full feed for a small nonempty batch.

This models a fixed snapshot and exact code lookup. Resolving eligibility, currency conversion and choosing among competing offers would require other rules.

Run `python3 -B check.py` with Python 3.10 or later. The independent reference formats printed codes and searches for their first occurrence. The checks cover seeds 1 and 2, interleaved rows, repeated requests, missing codes, all 120 orders of a five-row example and boundary values.
