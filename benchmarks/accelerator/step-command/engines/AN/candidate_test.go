package engine

import (
	"math/big"
	"math/rand"
	"testing"
)

// Each literal step reads only the old state. No period composition,
// sparse masks or machine-width calculations enter this reference.
func literalAN(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	d := len(state)
	x := make([]*big.Int, d)
	for j, v := range state {
		x[j] = big.NewInt(v)
	}
	for t := int64(0); t < ticks; t++ {
		next := make([]*big.Int, d)
		for i, row := range schedule[t%int64(len(schedule))] {
			sum := big.NewInt(row[d])
			for j, value := range x {
				var term big.Int
				term.SetInt64(row[j])
				sum.Add(sum, term.Mul(&term, value))
			}
			next[i] = sum
		}
		x = next
	}
	return x
}

func expectAN(t *testing.T, state []int64, schedule [][][]int64, ticks int64, want []*big.Int) {
	t.Helper()
	got, ok := Advance(state, schedule, ticks)
	if !ok || len(got) != len(want) {
		t.Fatalf("ticks %d, state %v, ok %v, result length %d, expected %d", ticks, state, ok, len(got), len(want))
	}
	for i, v := range got {
		if v == nil || v.Cmp(want[i]) != 0 {
			t.Fatalf("ticks %d, field %d got %v, expected %v", ticks, i, v, want[i])
		}
	}
	got[0].SetInt64(-71)
	for i := 1; i < len(got); i++ {
		if got[i].Cmp(want[i]) != 0 {
			t.Fatal("output fields share mutable storage")
		}
	}
}

func TestANSmallSchedules(t *testing.T) {
	rng := rand.New(rand.NewSource(530017))
	values := []int64{-1000000, -11, -2, -1, 0, 0, 1, 2, 7, 1000000}
	for trial := 0; trial < 384; trial++ {
		d := 1 + rng.Intn(6)
		state := make([]int64, d)
		for i := range state {
			state[i] = values[rng.Intn(len(values))]
		}
		steps := 1 + rng.Intn(7)
		if trial%19 == 0 {
			steps = 16
		}
		schedule := make([][][]int64, steps)
		for s := range schedule {
			schedule[s] = make([][]int64, d)
			for i := range state {
				row := make([]int64, d+1)
				switch trial % 5 {
				case 0:
					row[(i+1)%d] = 1
				case 1:
					// Every schedule resets at least one slot.
					if i != s%d {
						row[i] = -1
						row[rng.Intn(d)]++
					}
				case 2:
					for j := 0; j <= i; j++ {
						row[j] = int64(rng.Intn(5) - 2)
					}
				default:
					for j := range state {
						row[j] = values[rng.Intn(len(values))]
					}
				}
				row[d] = values[rng.Intn(len(values))]
				schedule[s][i] = row
			}
		}
		ticks := int64(rng.Intn(41))
		expectAN(t, state, schedule, ticks, literalAN(state, schedule, ticks))
	}
}

func TestANOrderAndRemainders(t *testing.T) {
	state := []int64{7, -11}
	swap := [][]int64{{0, 1, 0}, {1, 0, 0}}
	move := [][]int64{{1, 0, 3}, {0, 1, -5}}
	schedule := [][][]int64{swap, move, swap}
	for _, ticks := range []int64{0, 1, 2, 3, 4, 14, 15, 16, 17, 18, 19, 29, 43} {
		expectAN(t, state, schedule, ticks, literalAN(state, schedule, ticks))
	}
	// A complete period maps (x,y) to (x-5,y+3). One swap remains.
	const ticks int64 = 1000000000000000
	const turns int64 = ticks / 3
	want := []*big.Int{big.NewInt(-11 + 3*turns), big.NewInt(7 - 5*turns)}
	expectAN(t, state, schedule, ticks, want)
	if state[0] != 7 || state[1] != -11 || swap[0][1] != 1 || move[1][2] != -5 {
		t.Fatal("input was modified")
	}
}

func TestANShortPromotion(t *testing.T) {
	// Three multiplications already require a wide value, before the
	// first full period. The following reset makes the result small again.
	scale := [][]int64{{1000000, 0}}
	schedule := [][][]int64{scale, scale, scale, {{0, -5}}}
	state := []int64{1000000}
	for _, ticks := range []int64{2, 3, 4, 7, 16, 19, 32} {
		expectAN(t, state, schedule, ticks, literalAN(state, schedule, ticks))
	}
}

func TestANLargeClosedForms(t *testing.T) {
	const ticks int64 = 1000000000000000
	// Position increases by the old velocity, which drops by four
	// each step. The triangular contribution exceeds signed 64 bits.
	position := new(big.Int).Mul(big.NewInt(-2*ticks), big.NewInt(ticks-1))
	position.Add(position, big.NewInt(7-3*ticks))
	expectAN(t, []int64{7, -3}, [][][]int64{{{1, 1, 0}, {0, 1, -4}}}, ticks,
		[]*big.Int{position, big.NewInt(-3 - 4*ticks)})

	// On a 16-field rotation each field collects all offsets once per
	// lap. The offsets -8 through 7 sum to -8.
	state := make([]int64, 16)
	step := make([][]int64, 16)
	want := make([]*big.Int, 16)
	for i := range state {
		state[i] = int64(i*i - 45)
		step[i] = make([]int64, 17)
		step[i][(i+1)%16] = 1
		step[i][16] = int64(i - 8)
		want[i] = big.NewInt(state[i] - 8*(ticks/16))
	}
	expectAN(t, state, [][][]int64{step}, ticks, want)

	// A reset after an enormous coefficient cuts all old dependencies.
	reset := [][][]int64{{{-1000000, 1}}, {{0, -37}}}
	expectAN(t, []int64{-1000000}, reset, ticks, []*big.Int{big.NewInt(-37)})

	// Independent counters exceed int64 in both directions. A reset
	// among them must retain its constant instead of scaling it.
	counters := [][][]int64{{
		{1, 0, 0, 1000000},
		{0, 0, 0, 1000},
		{0, 0, 1, -999999},
	}}
	up := new(big.Int).Mul(big.NewInt(ticks), big.NewInt(1000000))
	down := new(big.Int).Mul(big.NewInt(ticks), big.NewInt(-999999))
	up.Add(up, big.NewInt(97))
	down.Add(down, big.NewInt(35))
	expectAN(t, []int64{97, -68, 35}, counters, ticks, []*big.Int{up, big.NewInt(1000), down})
}

func TestANBitBoundary(t *testing.T) {
	twice := [][][]int64{{{2, 0}}}
	top := new(big.Int).Lsh(big.NewInt(1), 4095)
	expectAN(t, []int64{1}, twice, 4095, []*big.Int{top})
	expectAN(t, []int64{-1}, twice, 4095, []*big.Int{new(big.Int).Neg(top)})
	for _, tc := range []struct{ start, ticks int64 }{
		{2, 4095}, {1, 4096}, {1, 1000000000000000}, {0, 1000000000000000},
	} {
		if got, ok := Advance([]int64{tc.start}, twice, tc.ticks); ok || got != nil {
			t.Fatalf("oversized calculation accepted for %v", tc)
		}
	}

	// A = I+N and B = 2(I-N), with N squared zero. Each period doubles
	// both entries. The last A has products larger than 4096 bits, but
	// it fixes equal coordinates, so the completed fields still fit.
	schedule := [][][]int64{
		{{300001, -300000, 0}, {300000, -299999, 0}},
		{{-599998, 600000, 0}, {-600000, 600002, 0}},
	}
	expectAN(t, []int64{1, 1}, schedule, 8191, []*big.Int{top, top})
}

func TestANMachineBoundary(t *testing.T) {
	values := []int64{-(1 << 63), -(1 << 63) + 1, -3037000500, -2, -1, 0, 1,
		2, 3037000500, 1<<63 - 2, 1<<63 - 1}
	for _, a := range values {
		for _, b := range values {
			for _, s := range values {
				exact := new(big.Int).Mul(big.NewInt(a), big.NewInt(b))
				exact.Add(exact, big.NewInt(s))
				got, ok := addMul(s, a, b)
				if ok != exact.IsInt64() || (ok && got != exact.Int64()) {
					t.Fatalf("%d + %d * %d gave %d, %v, expected %v", s, a, b, got, ok, exact)
				}
			}
		}
	}
}
