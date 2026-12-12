# Cash transfers and daily close reports

Run the checks from this directory with Python 3.10 or later and the standard library.

```sh
python3 -B check.py
```

`workload.cases(seed)` creates two independent lists of full snapshots from invented records. Each snapshot pairs a dictionary of account names and version numbers with a dictionary of the current versions and their JSON values. All amounts are integer cents.

## j-cash-transfers

The 28 intraday reports start with eight sites, each with a safe and eight tills. A normal update posts one to three transfers. Each pairs a till with the safe at the same site. Each account shows its opening balance, total debits and credits, current balance and journal. A receipt increases the cash asset by a debit. The corresponding credit reduces the source by exactly the same amount.

Most accounts stay unchanged at each poll. There are quiet polls and one export in reverse insertion order. At snapshot 11, counting from zero, an operator previews a 15,000-cent float for a new pop-up till. The preview is unposted. Withdrawing it restores the earlier safe version and drops the new till at snapshot 12. The approved 10,000-cent transfer at snapshot 13 uses a new reference. References cover both proposals and approvals.

## j-daily-close

Twenty trading days produce 24 reports covering 48 outlets. Every outlet has four signed balances. Sales are negative and refunds, the processing fee and the deposit are positive or zero. The four balances sum to zero. The fictional processor charges 165, 180 or 195 basis points once on daily sales net of refunds, rounding half cents upward.

Most balances change from day to day. Day 5 includes an unchanged sign-off refresh. On day 12 the operator opens day 11 for comparison, returns to day 12 and adds one late refund at outlet 7. Only that outlet’s refund, fee and deposit change in the correction.

## Versioning and checks

The generator assigns numbers by exact record equality within each stream. A cash record consists of its opening amount and its complete ordered transfer history. A close record is one signed amount. Equal records can share a number across names. Withdrawn versions keep their numbers on return. Each snapshot gets new dictionaries and fresh mutable payloads.

The checker pairs and replays journal entries, checks each settlement and correction, and compares complete JSON bytes against the saved version history. Byte totals include the final newline on every report.

| Stream | Snapshots | Names per snapshot | Bytes for seed 1 | Bytes for seed 2 |
|---|---:|---:|---:|---:|
| `j-cash-transfers` | 28 | 72–73 | 257,546 | 264,900 |
| `j-daily-close` | 24 | 192 | 125,383 | 125,247 |

These examples model a cash subledger and an illustrative settlement agreement. They omit tax, exchange rates and other business rules.
