# Arcade prize relay

A bank of linked arcade cabinets passes a light after each qualifying
hit. A cue identifies the cabinet and prize tier. Each complete wave
visits every cabinet once. Awards rise by one ticket per wave until a
jackpot closes the rotation. Some banks offer one-time entrance sequences
that merge into a shared welcome award before regular play.

The operator budgets ten tickets per hit. A query gives the next cue
and total tickets issued above budget. Negative totals mean unused tickets.
Audits can start at a saved regular cue or during a welcome sequence.

For example, a welcome award and two waves pay 20, 4, 7, 5 and 38 tickets.
The bank has issued 74 against a budget of 50 and returns to its first
regular cue.

The model assumes fixed rewards and ignores elapsed time and player skill.
Run `python3 -IBS -bb check.py` to verify the example and generated schedules.
