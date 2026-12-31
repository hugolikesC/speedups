package engine

import (
	"math/big"
	"math/rand"
	"slices"
	"testing"
)

// Literal reference for bounded horizons only. Each row sees the old vector.
func bwReference(state []int64, schedule [][][]int64, ticks int) []*big.Int {
	x := make([]*big.Int, len(state))
	for i, v := range state {
		x[i] = big.NewInt(v)
	}
	var product big.Int
	for tick := 0; tick < ticks; tick++ {
		step := schedule[tick%len(schedule)]
		y := make([]*big.Int, len(x))
		for i, row := range step {
			s := big.NewInt(row[len(x)])
			for j, v := range x {
				product.Mul(big.NewInt(row[j]), v)
				s.Add(s, &product)
			}
			y[i] = s
		}
		x = y
	}
	return x
}

func bwExpect(t *testing.T, state []int64, schedule [][][]int64, ticks int64, want []int64) {
	t.Helper()
	got, ok := Try(state, schedule, ticks)
	if !ok || !slices.Equal(got, want) {
		t.Fatalf("ticks %d state %v schedule %v got %v ok %t want %v", ticks, state, schedule, got, ok, want)
	}
}

func bwCompare(t *testing.T, state []int64, schedule [][][]int64, ticks int) {
	t.Helper()
	ref := bwReference(state, schedule, ticks)
	want := make([]int64, len(ref))
	for i, v := range ref {
		if !v.IsInt64() {
			t.Fatalf("bounded reference exceeded int64 at %d with %v", i, v)
		}
		want[i] = v.Int64()
	}
	bwExpect(t, state, schedule, int64(ticks), want)
}

func TestBWSmall(t *testing.T) {
	rng := rand.New(rand.NewSource(7631))
	for trial := 0; trial < 384; trial++ {
		d := 1 + rng.Intn(6)
		state := make([]int64, d)
		for i := range state {
			state[i] = int64(rng.Intn(21) - 10)
		}
		schedule := make([][][]int64, 1+rng.Intn(5))
		for k := range schedule {
			schedule[k] = make([][]int64, d)
			for i := range schedule[k] {
				row := make([]int64, d+1)
				for j := range row[:d] {
					row[j] = int64(rng.Intn(3) - 1)
				}
				row[d] = int64(rng.Intn(11) - 5)
				schedule[k][i] = row
			}
		}
		bwCompare(t, state, schedule, trial%20)
	}
}

func TestBWWideAndSparse(t *testing.T) {
	rng := rand.New(rand.NewSource(13087))
	for trial := 0; trial < 128; trial++ {
		d := 1 + trial%16
		state := make([]int64, d)
		for i := range state {
			state[i] = int64(rng.Intn(2000001) - 1000000)
		}
		schedule := make([][][]int64, 1+(trial*7+trial/16)%16)
		for k := range schedule {
			schedule[k] = make([][]int64, d)
			for i := range schedule[k] {
				row := make([]int64, d+1)
				if rng.Intn(10) != 0 {
					row[rng.Intn(d)] = int64(2*rng.Intn(2) - 1)
				}
				row[d] = int64(rng.Intn(201) - 100)
				schedule[k][i] = row
			}
		}
		bwCompare(t, state, schedule, 120+rng.Intn(111))
	}
}

func TestBWOrderAndOwnership(t *testing.T) {
	state := []int64{7, -3, 0}
	schedule := [][][]int64{
		{{0, 1, 0, 0}, {1, 0, 0, 0}, {1, 1, 0, 1}},
		{{0, 0, 0, -4}, {0, -1, 0, 3}, {0, 0, 1, 2}},
		{{1, 0, 1, 2}, {0, 1, 0, 4}, {0, 0, 0, 0}},
	}
	original := make([][][]int64, len(schedule))
	for k, step := range schedule {
		for _, row := range step {
			original[k] = append(original[k], slices.Clone(row))
		}
	}
	bwExpect(t, state, schedule, 1, []int64{-3, 7, 5})
	bwExpect(t, state, schedule, 2, []int64{-4, -4, 7})
	for _, n := range []int{0, 1, 2, 3, 4, 11, 19, 20, 21, 22, 23, 95, 211} {
		bwCompare(t, state, schedule, n)
		got, ok := Try(state, schedule, int64(n))
		if !ok {
			t.Fatalf("unexpected decline at %d", n)
		}
		got[0] = 983
		if !slices.Equal(state, []int64{7, -3, 0}) {
			t.Fatal("state changed or result aliases input")
		}
		for k, step := range schedule {
			for i, row := range step {
				if !slices.Equal(row, original[k][i]) {
					t.Fatal("input schedule changed")
				}
			}
		}
	}
}

func TestBWLong(t *testing.T) {
	const horizon int64 = 1_000_000_000_000_000
	// One remaining step after complete three-step periods.
	bwExpect(t, []int64{-7}, [][][]int64{{{1, 5}}, {{1, -8}}, {{1, 7}}}, horizon,
		[]int64{-7 + 4*(horizon/3) + 5})
	// The individual coefficient grows under squaring but 1 is fixed.
	bwExpect(t, []int64{1}, [][][]int64{{{1000000, -999999}}}, horizon, []int64{1})
	bwExpect(t, []int64{5}, [][][]int64{{{-1, 7}}}, horizon-1, []int64{2})
	// A reset leaves a two-cycle after the first step.
	bwExpect(t, []int64{6, 3}, [][][]int64{{{0, 0, -9}, {0, -1, 0}}}, horizon, []int64{-9, 3})
	// Two swapped fields gain two units each every two ticks.
	swap := [][][]int64{{{0, 1, 3}, {1, 0, -1}}}
	bwExpect(t, []int64{9, -5}, swap, horizon, []int64{9 + horizon, -5 + horizon})
	bwExpect(t, []int64{9, -5}, swap, horizon-1, []int64{horizon - 4, horizon + 6})
	// Three distinct moves repeat. The residual first tick reads old values.
	rotate := [][][]int64{{{0, 1, 0, 1}, {0, 0, 1, 2}, {1, 0, 0, 3}}}
	const shift = 6 * (horizon / 3)
	bwExpect(t, []int64{4, 8, 13}, rotate, horizon, []int64{9 + shift, 15 + shift, 7 + shift})
	// Five distinct moves force powering. A full lap adds 1+2+3+4+5.
	five := [][][]int64{{
		{0, 1, 0, 0, 0, 1}, {0, 0, 1, 0, 0, 2}, {0, 0, 0, 1, 0, 3},
		{0, 0, 0, 0, 1, 4}, {1, 0, 0, 0, 0, 5},
	}}
	const gain = 15 * (horizon / 5)
	bwExpect(t, []int64{1, 3, 7, 11, 13}, five, horizon,
		[]int64{1 + gain, 3 + gain, 7 + gain, 11 + gain, 13 + gain})
	const n int64 = 3_000_000_000
	triangular := [][][]int64{{{1, 0, 1}, {1, 1, 0}}}
	bwExpect(t, []int64{0, 0}, triangular, n, []int64{n, (n / 2) * (n - 1)})
}

func TestBWGrowth(t *testing.T) {
	double := [][][]int64{{{2, 0}}}
	bwExpect(t, []int64{-1}, double, 63, []int64{-1 << 63})
	bwExpect(t, []int64{-1}, [][][]int64{{{1, 16384}}}, 1<<49, []int64{1<<63 - 1})
	bwExpect(t, []int64{16384}, [][][]int64{{{1, -16384}}}, (1<<49)+1, []int64{-1 << 63})
	tooBig := bwReference([]int64{1}, double, 63)[0]
	if tooBig.IsInt64() || tooBig.Cmp(new(big.Int).Lsh(big.NewInt(1), 63)) != 0 {
		t.Fatal("bad reference for positive 2^63")
	}
	for _, tc := range []struct {
		state    []int64
		schedule [][][]int64
		ticks    int64
	}{
		{[]int64{1}, double, 63},
		{[]int64{-1}, double, 64},
		{[]int64{1}, double, 1_000_000_000_000_000},
		{[]int64{0}, [][][]int64{{{1, 16384}}}, 1 << 49},
		{[]int64{0, 0}, [][][]int64{{{1, 0, 1}, {1, 1, 0}}}, 1_000_000_000_000_000},
		{[]int64{1000000}, [][][]int64{{{1000000, 0}}}, 3},
	} {
		if got, ok := Try(tc.state, tc.schedule, tc.ticks); ok || got != nil {
			t.Fatalf("expected nil and false at %d got %v and %t", tc.ticks, got, ok)
		}
	}
}

func TestBWArithmetic(t *testing.T) {
	values := []int64{-1 << 63, -1<<63 + 1, -1 << 62, -1<<31 - 1, -1 << 31, -17, -2, -1, 0, 1, 2, 17, 1<<31 - 1, 1 << 31, 1 << 62, 1<<63 - 2, 1<<63 - 1}
	for _, a := range values {
		for _, b := range values {
			x, y := big.NewInt(a), big.NewInt(b)
			check := func(name string, want *big.Int, got int64, ok bool) {
				if ok != want.IsInt64() || ok && want.Int64() != got {
					t.Fatalf("%s on %d and %d got %d ok %t want %v", name, a, b, got, ok, want)
				}
			}
			sum, ok := bwAdd(a, b)
			check("add", new(big.Int).Add(x, y), sum, ok)
			diff, ok := bwSub(a, b)
			check("subtract", new(big.Int).Sub(x, y), diff, ok)
			product, ok := bwMul(a, b)
			check("multiply", new(big.Int).Mul(x, y), product, ok)
		}
	}
}

func TestBWDenseCancellation(t *testing.T) {
	// The first step gives all fields the same large value. Each later
	// dot product cancels in adjacent pairs without overflowing a prefix.
	state := make([]int64, 16)
	step := make([][]int64, 16)
	for i := range state {
		state[i] = 100000
		if i%2 != 0 {
			state[i] = -state[i]
		}
		step[i] = make([]int64, 17)
		for j := 0; j < 16; j += 2 {
			step[i][j], step[i][j+1] = 1000000, -1000000
		}
		step[i][16] = -11
	}
	schedule := [][][]int64{step}
	bwCompare(t, state, schedule, 2)
	bwCompare(t, state, schedule, 47)
}

func TestBWPartialAfterPower(t *testing.T) {
	// Each pair of steps increments the first field by one and adds
	// its new value to the second. A final odd step changes only the first.
	schedule := [][][]int64{{{1, 0, 1}, {0, 1, 0}}, {{1, 0, 0}, {1, 1, 0}}}
	const pairs int64 = 4_000_000_000
	bwExpect(t, []int64{0, -31}, schedule, 2*pairs+1,
		[]int64{pairs + 1, (pairs/2)*(pairs+1) - 31})
}
