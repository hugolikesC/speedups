# Storing uniform batches until dispatch

A supplier delivers one standard crate of team uniforms before each of n nights. All crates leave together after the last night. On night x the warehouse holds x+1 crates with n−x nights remaining. Their product counts the crate-nights still committed by stock already present. Future deliveries do not count yet.

The warehouse quotes a lower nightly rate when that commitment reaches a target. The target is 40 to 80 percent of the planned peak, rounded up with a minimum of 30 crate-nights. Commitment rises and then falls, so a long booking earns the discount in the middle.

The seed sets the contract terms. Each night costs at least the minimum rack rental at the applicable rate, plus a surcharge per crate beyond normal capacity. The result is integer cents. An empty booking costs nothing. The model assumes identical crates, ample overflow space and no early collections.
