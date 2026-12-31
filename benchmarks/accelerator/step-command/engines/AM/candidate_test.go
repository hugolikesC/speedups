package engine

import (
	"math/big"
	"math/rand"
	"slices"
	"testing"
)

// Independent reference. Each short literal step allocates a new vector
// and reads only the previous one. No composition or shared scratch.
func amLiteral(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	if ticks > 128 {
		panic("literal reference only accepts small schedules")
	}
	current := make([]*big.Int, len(state))
	for i, x := range state {
		current[i] = big.NewInt(x)
	}
	for tick := int64(0); tick < ticks; tick++ {
		step := schedule[tick%int64(len(schedule))]
		next := make([]*big.Int, len(state))
		for i, row := range step {
			value := big.NewInt(row[len(state)])
			for j, x := range current {
				product := new(big.Int).Mul(big.NewInt(row[j]), x)
				value.Add(value, product)
			}
			next[i] = value
		}
		current = next
	}
	return current
}

func amRequire(t *testing.T, state []int64, schedule [][][]int64, ticks int64, want []*big.Int) {
	t.Helper()
	original := slices.Clone(state)
	rows := make([][]int64, 0, len(schedule)*len(state))
	for _, step := range schedule {
		for _, row := range step {
			rows = append(rows, slices.Clone(row))
		}
	}
	got, ok := Advance(state, schedule, ticks)
	if !ok || len(got) != len(want) {
		t.Fatalf("declined or wrong shape at %d ticks with state %v", ticks, state)
	}
	for i, x := range got {
		if x == nil || x.Cmp(want[i]) != 0 || x.BitLen() > 4096 {
			t.Fatalf("at %d ticks field %d gave %v, expected %v", ticks, i, x, want[i])
		}
	}
	// A caller is allowed to change one returned field independently.
	got[0].Add(got[0], big.NewInt(1))
	for i := 1; i < len(got); i++ {
		if got[i].Cmp(want[i]) != 0 {
			t.Fatal("two returned fields share mutable storage")
		}
	}
	if !slices.Equal(state, original) {
		t.Fatal("modified input state")
	}
	k := 0
	for _, step := range schedule {
		for _, row := range step {
			if !slices.Equal(row, rows[k]) {
				t.Fatal("modified input schedule")
			}
			k++
		}
	}
}

func TestAMSmall(t *testing.T) {
	rng := rand.New(rand.NewSource(5353017))
	for trial := 0; trial < 336; trial++ {
		d := 1 + rng.Intn(6)
		length := 1 + rng.Intn(7)
		state := make([]int64, d)
		for i := range state {
			state[i] = int64(rng.Intn(25) - 12)
		}
		schedule := make([][][]int64, length)
		for phase := range schedule {
			step := make([][]int64, d)
			for i := range step {
				row := make([]int64, d+1)
				switch rng.Intn(6) {
				case 0:
					// Reset to a constant.
				case 1:
					row[(i+1)%d] = -1
				case 2:
					row[i] = 1
				default:
					for j := 0; j < d; j++ {
						row[j] = int64(rng.Intn(5) - 2)
					}
				}
				row[d] = int64(rng.Intn(17) - 8)
				step[i] = row
			}
			schedule[phase] = step
		}
		ticks := int64(rng.Intn(80))
		switch trial % 11 {
		case 0:
			ticks = 0
		case 1:
			ticks = 1
		case 2:
			ticks = int64(2*length - 1)
		case 3:
			ticks = int64(2 * length)
		case 4:
			ticks = int64(9*length + length/2)
		}
		amRequire(t, state, schedule, ticks, amLiteral(state, schedule, ticks))
	}
}

func TestAMSharedInputsAndOrder(t *testing.T) {
	// Both state and some step rows share backing storage.
	shared := []int64{2, -1, 3}
	state := shared[:2]
	reset := [][]int64{shared, shared}
	exchange := [][]int64{{0, 1, -2}, {1, 0, 5}}
	overwrite := [][]int64{{0, 0, -3}, {-1, 2, 1}}
	schedule := [][][]int64{exchange, reset, overwrite, exchange, reset}
	for _, ticks := range []int64{0, 1, 2, 4, 5, 6, 10, 11, 14, 15, 22, 79} {
		amRequire(t, state, schedule, ticks, amLiteral(state, schedule, ticks))
	}
}

func TestAMFullDimensions(t *testing.T) {
	state := make([]int64, 16)
	schedule := make([][][]int64, 16)
	for i := range state {
		state[i] = 1000000
		step := make([][]int64, 16)
		for j := range step {
			row := make([]int64, 17)
			for k := range row {
				row[k] = 1000000
			}
			step[j] = row
		}
		schedule[i] = step
	}
	// Absolute values grow by fewer than 25 bits per step.
	for _, ticks := range []int64{1, 31, 32, 49} {
		amRequire(t, state, schedule, ticks, amLiteral(state, schedule, ticks))
	}
}

func TestAMHugePolynomial(t *testing.T) {
	const n int64 = 1000000000000000
	// x advances by three, y accumulates old x, z accumulates old y.
	schedule := [][][]int64{{{1, 0, 0, 3}, {1, 1, 0, 0}, {0, 1, 1, 0}}}
	state := []int64{-2, 5, -7}
	pairs := new(big.Int).Binomial(n, 2)
	triples := new(big.Int).Binomial(n, 3)
	x := big.NewInt(3*n - 2)
	y := new(big.Int).Mul(big.NewInt(3), pairs)
	y.Add(y, big.NewInt(5-2*n))
	z := new(big.Int).Mul(big.NewInt(3), triples)
	z.Sub(z, new(big.Int).Mul(big.NewInt(2), pairs))
	z.Add(z, big.NewInt(5*n-7))
	amRequire(t, state, schedule, n, []*big.Int{x, y, z})
}

func TestAMHugeResidual(t *testing.T) {
	const n int64 = 1000000000000000
	// A full period translates by (-3,7). The one remaining step
	// exchanges the fields before adding the first pair of offsets.
	schedule := [][][]int64{
		{{0, 1, 3}, {1, 0, -5}},
		{{0, 1, 0}, {1, 0, 0}},
		{{1, 0, 2}, {0, 1, 4}},
	}
	q := n / 3
	amRequire(t, []int64{11, -8}, schedule, n,
		[]*big.Int{big.NewInt(-5 + 7*q), big.NewInt(6 - 3*q)})

	// One exchange becomes a translation only after the first square.
	swap := [][][]int64{{{0, 1, 1}, {1, 0, 4}}}
	shift := 5 * (n / 2)
	amRequire(t, []int64{-2, 3}, swap, n,
		[]*big.Int{big.NewInt(shift - 2), big.NewInt(shift + 3)})
}

func TestAMGrowthAndCancellation(t *testing.T) {
	double := [][][]int64{{{2, 0}}}
	limit := new(big.Int).Lsh(big.NewInt(1), 4095)
	// The requested state fits. An unnecessary extra square would not.
	amRequire(t, []int64{1}, double, 4095, []*big.Int{limit})

	// Two complete products exceed the ceiling during the residual dot
	// product. Their sum vanishes and every completed entry is in range.
	cancellation := [][][]int64{
		{{1, 0, 0, 0}, {0, 1, 0, 0}, {1000000, -1000000, 0, 0}},
		{{2, 0, 0, 0}, {0, 2, 0, 0}, {0, 0, 0, 0}},
	}
	amRequire(t, []int64{1, 1, 1}, cancellation, 8191,
		[]*big.Int{limit, limit, big.NewInt(0)})

	// Each full period maps (x,y) to (2y,2y). After 4095 periods
	// the first residual step overshoots, even though the next step
	// would overwrite the large field with an in-range value.
	restore := [][][]int64{
		{{2, 0, 0}, {0, 1, 0}},
		{{0, 1, 0}, {0, 1, 0}},
		{{2, 0, 0}, {0, 2, 0}},
	}
	amRequire(t, []int64{1, 1}, restore, 3*4095, []*big.Int{limit, limit})
	if got, ok := Advance([]int64{1, 1}, restore, 3*4095+2); ok || got != nil {
		t.Fatal("accepted an oversized residual state before a reset")
	}

	for _, test := range []struct{ start, ticks int64 }{
		{1, 4096}, {2, 4095}, {0, 4096}, {-1, 1000000000000000},
	} {
		got, ok := Advance([]int64{test.start}, double, test.ticks)
		if ok || got != nil {
			t.Fatalf("failed to decline growth from %d over %d ticks", test.start, test.ticks)
		}
	}
}
