package engine

import (
	"math/big"
	"testing"
)

const longRun int64 = 1_000_000_000_000_000

// Apply each original assignment to the preceding vector. This reference
// neither composes transforms nor packs the affine constant into the state.
func literal(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	if ticks > 128 {
		panic("literal reference limited to short runs")
	}
	x := make([]*big.Int, len(state))
	for i, v := range state {
		x[i] = big.NewInt(v)
	}
	for t := int64(0); t < ticks; t++ {
		next := make([]*big.Int, len(x))
		for i, r := range schedule[t%int64(len(schedule))] {
			z := big.NewInt(r[len(x)])
			for j, v := range x {
				product := new(big.Int).Mul(big.NewInt(r[j]), v)
				z.Add(z, product)
			}
			next[i] = z
		}
		x = next
	}
	return x
}

func requireValues(t *testing.T, state []int64, schedule [][][]int64, ticks int64, want []*big.Int) []*big.Int {
	t.Helper()
	got, ok := Advance(state, schedule, ticks)
	if !ok || len(got) != len(want) {
		t.Fatalf("ticks %d, state %v, expected %d fields, got %d, ok %v", ticks, state, len(want), len(got), ok)
	}
	for i := range want {
		if got[i] == nil || got[i].Cmp(want[i]) != 0 {
			t.Fatalf("ticks %d field %d, got %v, want %v", ticks, i, got[i], want[i])
		}
	}
	return got
}

func TestLiteralSchedules(t *testing.T) {
	seed := int64(671839)
	draw := func(n int) int {
		seed = seed * 48271 % 2147483647
		return int(seed % int64(n))
	}
	for trial := 0; trial < 384; trial++ {
		d, width := 1+draw(6), 1+trial%16
		state := make([]int64, d)
		for i := range state {
			state[i] = int64(draw(2000001) - 1000000)
		}
		schedule := make([][][]int64, width)
		for k := range schedule {
			step := make([][]int64, d)
			for i := range step {
				r := make([]int64, d+1)
				switch draw(6) {
				case 0:
					// Reset, including a possible zero row.
				case 1:
					r[draw(d)] = 1
				case 2:
					r[i] = -1
				case 3:
					r[i] = 1
					r[draw(d)] += int64(draw(3) - 1)
				default:
					for j := 0; j < d; j++ {
						r[j] = int64(draw(7) - 3)
					}
				}
				r[d] = int64(draw(15) - 7)
				step[i] = r
			}
			schedule[k] = step
		}
		sizes := [...]int{0, 1, 31, 32, 33, 2*width - 1, 3*width + 1, 60 + draw(28), 97}
		ticks := int64(sizes[trial%len(sizes)])
		requireValues(t, state, schedule, ticks, literal(state, schedule, ticks))
	}
}

func TestLongPartialPeriod(t *testing.T) {
	schedule := [][][]int64{
		{{1, 0, 0, 5}, {1, 1, 0, 0}, {0, 0, 0, 7}},
		{{1, 0, 0, -2}, {1, 1, 0, 0}, {0, 0, 1, 1}},
		{{1, 0, 0, 0}, {-1, 1, 0, 0}, {0, 0, -1, 0}},
	}
	state := []int64{4, -7, 11}
	// A period maps (x,y,z) to (x+3,y+x+2,-8). One step remains.
	k := longRun / 3
	x := 4 + 3*k
	y := new(big.Int).Binomial(k, 2)
	y.Mul(y, big.NewInt(3))
	y.Add(y, big.NewInt(-7+6*k+x))
	requireValues(t, state, schedule, longRun, []*big.Int{big.NewInt(x + 5), y, big.NewInt(7)})
}

func TestIndependentFields(t *testing.T) {
	schedule := [][][]int64{{
		{1, 0, 0, 0, 1000000},
		{0, -1, 0, 0, 9},
		{0, 0, 0, 0, -77},
		{0, 0, 0, 1, 0},
	}}
	state := []int64{-77, 4, 12, -5}
	for _, ticks := range []int64{longRun - 1, longRun} {
		x := new(big.Int).Mul(big.NewInt(ticks), big.NewInt(1000000))
		x.Sub(x, big.NewInt(77))
		want := []*big.Int{x, big.NewInt(4 + ticks%2), big.NewInt(-77), big.NewInt(-5)}
		requireValues(t, state, schedule, ticks, want)
	}
}

func TestWideTranslationFromTwoShears(t *testing.T) {
	// The second shear reads the incremented y. A full period restores
	// y and reduces x by a trillion, independent of the original y.
	schedule := [][][]int64{
		{{1, 1000000, 0}, {0, 1, 1000000}},
		{{1, -1000000, 0}, {0, 1, -1000000}},
	}
	for _, ticks := range []int64{longRun - 1, longRun} {
		x := new(big.Int).Mul(big.NewInt(ticks/2), big.NewInt(-1_000_000_000_000))
		x.Add(x, big.NewInt(13-7_000_000*(ticks%2)))
		y := big.NewInt(-7 + 1_000_000*(ticks%2))
		requireValues(t, []int64{13, -7}, schedule, ticks, []*big.Int{x, y})
	}
}

func TestWideSharedResets(t *testing.T) {
	schedule := [][][]int64{
		{{0, 0, 0, 1000000}, {0, 0, 0, 1}, {0, 0, 0, -1}},
		{{1000000, 0, 0, 0}, {0, 1, 0, 0}, {0, 0, 1, 0}},
		{{1, 0, 0, 0}, {1, 0, 0, 0}, {1, 0, 0, 0}},
	}
	state := []int64{5, -13, 2}
	k := big.NewInt(1_000_000_000_000)
	want := []*big.Int{k, k, k}
	got := requireValues(t, state, schedule, longRun-1, want)
	got[0].SetInt64(-48)
	if got[1].Cmp(k) != 0 || got[2].Cmp(k) != 0 {
		t.Fatal("equal returned fields share storage")
	}
	requireValues(t, state, schedule, longRun-1, want)
	if got[0].Int64() != -48 || state[0] != 5 || schedule[0][0][3] != 1000000 {
		t.Fatal("mutated input or previous answer")
	}
}

func TestPermutationWithDisplacements(t *testing.T) {
	const d = 16
	step := make([][]int64, d)
	initial := make([]int64, d)
	for i := range step {
		step[i] = make([]int64, d+1)
		step[i][(i+1)%d] = 1
		step[i][d] = int64(999980 + i)
		initial[i] = int64(3*i - 7)
	}
	ticks := longRun - 3
	tail := int(ticks % d)
	turns := new(big.Int).Mul(big.NewInt(ticks/d), big.NewInt(999980*d+120))
	want := make([]*big.Int, d)
	for i := range want {
		extra := initial[(i+tail)%d]
		for j := 0; j < tail; j++ {
			extra += int64(999980 + (i+j)%d)
		}
		want[i] = new(big.Int).Add(turns, big.NewInt(extra))
	}
	requireValues(t, initial, [][][]int64{step}, ticks, want)
}

func TestDenseCancellation(t *testing.T) {
	const d = 16
	step := make([][]int64, d)
	initial := make([]int64, d)
	want := make([]*big.Int, d)
	for i := range step {
		step[i] = make([]int64, d+1)
		for j := 0; j < d; j++ {
			if j < d/2 {
				step[i][j] = 1000000
			} else {
				step[i][j] = -1000000
			}
		}
		step[i][d] = 1
		initial[i] = int64(i)
		want[i] = big.NewInt(1)
	}
	// After one step all values agree, so subsequent linear terms cancel.
	requireValues(t, initial, [][][]int64{step}, longRun, want)
}

func TestFinalSumControlsGrowth(t *testing.T) {
	// The matrix is twice identity plus a square-zero matrix whose
	// two rows agree. On equal coordinates, only the doubling survives.
	// At the last selected bit both products exceed 4096 bits individually.
	step := [][]int64{{1000000, -999998, 0}, {999998, -999996, 0}}
	limit := new(big.Int).Lsh(big.NewInt(1), 4095)
	requireValues(t, []int64{1, 1}, [][][]int64{step}, 4095, []*big.Int{limit, limit})

	// Exercise the full incoming width, then cancellation of 8191-bit products.
	var s sum
	var tmp big.Int
	for j := 0; j < 17; j++ {
		s.product(integer(cutoff-1), integer(1-cutoff), &tmp)
	}
	v, ok := s.finish(&tmp)
	if !ok || v.wide == nil || v.wide.Cmp(big.NewInt(-17*(cutoff-1)*(cutoff-1))) != 0 {
		t.Fatal("narrow accumulator boundary")
	}
	negative := new(big.Int).Neg(limit)
	s.product(value{wide: limit}, value{wide: limit}, &tmp)
	s.product(value{wide: limit}, value{wide: negative}, &tmp)
	s.product(integer(-3), integer(7), &tmp)
	v, ok = s.finish(&tmp)
	if !ok || v.wide != nil || v.word != -21 || limit.BitLen() != 4096 {
		t.Fatal("wide cancellation")
	}
}

func TestGrowthDecline(t *testing.T) {
	twice := [][][]int64{{{2, 0}}}
	limit := new(big.Int).Lsh(big.NewInt(-1), 4095)
	requireValues(t, []int64{-1}, twice, 4095, []*big.Int{limit})
	for _, example := range []struct {
		start int64
		steps [][][]int64
		ticks int64
	}{
		{1, twice, longRun},
		{0, twice, 4096},                           // oversized power, even on the zero state
		{2, twice, 4095},                           // power fits but state does not
		{1, [][][]int64{{{2, 0}}, {{1, 0}}}, 8191}, // oversized literal residual
	} {
		got, ok := Advance([]int64{example.start}, example.steps, example.ticks)
		if ok || got != nil {
			t.Fatalf("expected nil and false at %d ticks", example.ticks)
		}
	}
}
