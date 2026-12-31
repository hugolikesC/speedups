// Package expert advances the eight-week van service schedule.
package expert

import "math/big"

// Advance applies the route and both service contracts from the supplied state.
func Advance(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	meter, workshop, tyres := state[0], state[1], state[2]
	paid, reserve := state[3], state[4]
	if ticks < 3 {
		// The first two weeks only add mileage and deposits.
		for i := int64(0); i < ticks; i++ {
			meter += schedule[i][0][5]
			reserve += schedule[i][4][5]
		}
		return []*big.Int{big.NewInt(meter), big.NewInt(workshop), big.NewInt(tyres), big.NewInt(paid), big.NewInt(reserve)}
	}

	var km [9]int64
	for i, week := range schedule {
		km[i+1] = km[i] + week[0][5]
	}
	cycles, phase := ticks/8, ticks%8
	covered := cycles * km[8]
	base := meter + covered

	// The payment rows include that week's travel in their constant term.
	t, w := schedule[2], schedule[4]
	tr, wr := -t[3][2], -w[3][1]
	tf, wf := t[3][5]-tr*t[0][5], w[3][5]-wr*w[0][5]
	cycleBill := (tr+wr)*km[8] + 2*tf + wf

	switch {
	case phase < 3:
		tyres = base - schedule[7][0][5]
	case phase < 7:
		tyres = base + km[3]
	default:
		tyres = base + km[7]
	}
	if ticks >= 5 {
		workshop = base + km[5]
		if phase < 5 {
			workshop -= km[8]
		}
	}

	// Remove the complete-cycle mileage already included in cycleBill.
	adjust := tr*(tyres-state[2]-covered) + wr*(workshop-state[1]-covered)
	adjust += ((phase+1)/4)*tf + ((phase+3)/8)*wf
	paid += adjust
	depositRate := wr + tr + 2
	reserve += cycles*(depositRate*km[8]-cycleBill) + depositRate*km[phase] - adjust

	// The recurring charge is at most 110400 cents. The adjusted initial
	// payment is below one million in magnitude, leaving room for 2^46 cycles.
	var total *big.Int
	if cycles <= 1<<46 {
		total = big.NewInt(cycles*cycleBill + paid)
	} else {
		total = new(big.Int).Mul(big.NewInt(cycles), big.NewInt(cycleBill))
		total.Add(total, big.NewInt(paid))
	}
	return []*big.Int{
		big.NewInt(base + km[phase]), big.NewInt(workshop), big.NewInt(tyres),
		total, big.NewInt(reserve),
	}
}
