# Jumping between streak checkpoints

Each phrase has six to nine beats. Its only checkpoint is hit two or three. The penultimate beat may be a miss. Sum the score offsets for a complete phrase and its requested prefix. Multiply the complete sum by the number of repeats, then subtract one per checkpoint because its offset includes part of the bonus.

Starting at streak s, the next t consecutive hits earn t(2s+t+1)/2 bonus points. With no miss, every bonus through the last checkpoint has been paid, including the initial pending balance. Later hits remain pending. Before the first checkpoint, everything stays pending.

A miss clears both counters after the checkpoint. Exactly one hit follows it before the phrase repeats. Thus every subsequent checkpoint at position c pays the sum from one through c+1. The first payout still uses the supplied counters. The final prefix determines which bonuses remain unpaid.

These identities hold for signed starting values. The specialist reads at most one phrase and uses a fixed number of integer calculations regardless of the horizon. Different checkpoint placements would require revisiting the formulas.
