package expert

import "math/big"

// movement records only charges since the initial state.
type movement struct {
	cars                               [3]int64
	loaded, loadedKM, emptyKM, trainKM int64
}

func (m *movement) run(steps [][][]int64) {
	for _, step := range steps {
		// The east row reads the port column on east departures only.
		site := 1 - step[0][2]
		km := step[6][2]
		outward, returning := m.cars[site], m.cars[2]
		m.loaded += outward
		m.loadedKM += outward * km
		m.emptyKM += returning * km
		m.trainKM += step[7][8]
		m.cars[site], m.cars[2] = returning, outward
	}
}

// Advance handles the two-elevator shuttle ledger and its repeating roster.
func Advance(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	size := len(schedule)
	// An odd permutation on three blocks squares to the identity.
	// An even permutation cubed is the identity, including a fixed roster.
	rosters := 3 - size%2
	span := int64(rosters * size)
	cycles, tail := ticks/span, int(ticks%span)
	completed, partial := tail/size, tail%size

	// Keep the exact stopping positions. Continue a copy from this point
	// to obtain one cycle's charges without walking the prefix twice.
	end := movement{cars: [3]int64{state[0], state[1], state[2]}}
	for i := 0; i < completed; i++ {
		end.run(schedule)
	}
	end.run(schedule[:partial])
	if cycles != 0 {
		whole := end
		whole.run(schedule[partial:])
		for i := completed + 1; i < rosters; i++ {
			whole.run(schedule)
		}
		// Consecutive loads use distinct blocks, as do consecutive
		// returns. Each pair therefore carries at most 77+61 cars per
		// direction over at most 123 km each. Even with opening charges,
		// either distance total stays below 8.49e18 through 10^15 ticks.
		end.loaded += cycles * whole.loaded
		end.loadedKM += cycles * whole.loadedKM
		end.emptyKM += cycles * whole.emptyKM
		end.trainKM += cycles * whole.trainKM
	}

	// Port stock increases by loaded arrivals minus empty departures.
	empty := end.loaded + state[2] - end.cars[2]
	values := [8]int64{
		end.cars[0], end.cars[1], end.cars[2],
		state[3] + end.loaded, state[4] + empty,
		state[5] + end.loadedKM, state[6] + end.emptyKM, state[7] + end.trainKM,
	}
	var fields [8]big.Int
	answer := make([]*big.Int, len(fields))
	for i, value := range values {
		answer[i] = fields[i].SetInt64(value)
	}
	return answer
}
