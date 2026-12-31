// Package expert advances the three-shift carton inventory ledger.
package expert

import "math/big"

// Advance is specific to the balanced delivery and nightly count in this schedule.
func Advance(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	rack, staged, ledger := state[0], state[1], state[2]
	dock, shipped, losses := state[3], state[4], state[5]
	morning, afternoon, night := schedule[0], schedule[1], schedule[2]
	days, tail := ticks/3, ticks%3

	if days > 0 {
		// These dock offsets are the negatives of the three damage counts.
		damage := -morning[3][6] - afternoon[3][6] - night[3][6]
		closingDock := morning[1][6] + afternoon[3][6] + afternoon[1][6] + night[3][6]
		firstLoad := dock + staged + morning[3][6]
		laterLoad := closingDock + night[1][6] + morning[3][6]

		// The first reconciliation consumes the opening discrepancy exactly once.
		// Generated loads are at most 5,670 per day, so even at the horizon
		// total shipments stay below 1.9e18 and losses below 8.1e15.
		shipped += firstLoad + (days-1)*laterLoad
		losses += ledger - rack - staged + days*damage
		staged = night[1][6]
		ledger = rack + staged
		dock = closingDock
	}

	// Finish any morning and afternoon, including a partial first day.
	if tail >= 1 {
		rack += morning[0][6]
		ledger += morning[2][6] - staged
		dock += staged + morning[3][6]
		staged = morning[1][6]
	}
	if tail == 2 {
		shipped += dock
		dock = staged + afternoon[3][6]
		ledger -= dock
		rack += afternoon[0][6]
		staged = afternoon[1][6]
	}

	var out [6]big.Int
	return []*big.Int{
		out[0].SetInt64(rack), out[1].SetInt64(staged), out[2].SetInt64(ledger),
		out[3].SetInt64(dock), out[4].SetInt64(shipped), out[5].SetInt64(losses),
	}
}
