# Two-stop picking trips along a warehouse cross aisle

A cart starts at dispatch and collects one tote at each of two aisle entrances. It visits the nearer entrance first and returns directly from the farther one. A test schedule covers every distinct pair once. The answer is total time in milliseconds.

The lead distance to the first entrance and the pitch between entrances are whole metres. Travel rates in milliseconds per metre increase with each tote. Each pickup adds a fixed handoff time. The model omits turns, queues and acceleration.

The specialist charges each pair for a trip to the first two entrances. Each triple of entrances adds one pitch before the first pickup for one pair and one between pickups for another. Both extra pitches also increase return travel. Counting pairs and triples gives an exact cubic formula. Trillion-entrance inputs test arithmetic beyond any physical warehouse.
