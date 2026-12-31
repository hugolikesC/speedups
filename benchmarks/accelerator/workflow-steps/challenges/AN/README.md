# Walking backwards through state zero

On a descending ring, subtracting one more step at state zero wraps to the last ring state. A tail above the ring makes the last array element a different destination. These cases probe both sides of the wrap, including exact turns and large negative index differences.

The full 4,096-step descent totals zero. One more step lowers that total by a million. Other walks enter every phase of a ring, merge at several depths or skip twelve labels at once. Short requests give a direct loop little work. Decreasing horizons and duplicate requests check output order.

Expected answers use hand calculations, arithmetic progressions, telescoping charges or a single recorded orbit. The checker independently doubles transition blocks, replays short walks and checks consecutive answers against the cost of the departing state.
