// Package expert advances the warehouse's repeating Monday-to-Sunday plan.
package expert

import "math/big"

// Advance assumes the generator's Sunday closing balances and delivery groups.
// Each daily increment is below 1800, so even 10^15 days fit in signed int64.
func Advance(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	dock, shelf, staged := state[0], state[1], state[2]
	received, sent, nights := state[3], state[4], state[5]

	if weeks := ticks / 7; weeks != 0 {
		// The Sunday load starts on the dock. Tuesday and Thursday
		// receive the other two loads. Weekly departures match receipts.
		tuesday, thursday := schedule[1], schedule[3]
		flow := dock + tuesday[0][6] + thursday[0][6]
		// A carton spends a night on the dock and one staged. Those
		// picked on the second or third day also wait on the shelf.
		waiting := tuesday[2][6] + thursday[2][6] + schedule[5][2][6] + 2*staged
		received += weeks * flow
		sent += weeks * flow
		nights += weeks * (7*shelf + 2*flow + waiting)
	}

	// The three physical balances return to their opening values on Sunday.
	for _, step := range schedule[:ticks%7] {
		arriving, picked := step[0][6], step[2][6]
		sent += staged
		shelf += dock - picked
		dock, staged = arriving, picked
		received += arriving
		nights += dock + shelf + staged
	}

	var fields [6]big.Int
	return []*big.Int{
		fields[0].SetInt64(dock),
		fields[1].SetInt64(shelf),
		fields[2].SetInt64(staged),
		fields[3].SetInt64(received),
		fields[4].SetInt64(sent),
		fields[5].SetInt64(nights),
	}
}
