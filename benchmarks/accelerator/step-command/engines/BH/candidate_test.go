package engine

import (
	"math/big"
	"math/rand"
	"testing"
)

// Literal reference for small tick counts. Every row reads the same old state.
func bhLiteral(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	prev := make([]*big.Int, len(state))
	for i, value := range state {
		prev[i] = big.NewInt(value)
	}
	for t := int64(0); t < ticks; t++ {
		step := schedule[t%int64(len(schedule))]
		next := make([]*big.Int, len(state))
		for i, row := range step {
			next[i] = big.NewInt(row[len(state)])
			for j, old := range prev {
				var term big.Int
				term.Mul(old, big.NewInt(row[j]))
				next[i].Add(next[i], &term)
			}
		}
		prev = next
	}
	return prev
}

func bhRequire(t *testing.T, state []int64, schedule [][][]int64, ticks int64, want []*big.Int) {
	t.Helper()
	got, ok := Advance(state, schedule, ticks)
	if !ok || len(got) != len(state) || len(want) != len(state) {
		t.Fatalf("ticks %d, d %d, unexpected result length %d or status %t", ticks, len(state), len(got), ok)
	}
	for i, x := range got {
		if x == nil || x.Cmp(want[i]) != 0 {
			t.Fatalf("ticks %d, field %d, got %v, want %v", ticks, i, x, want[i])
		}
	}
	got[0].Add(got[0], big.NewInt(1))
	for i := 1; i < len(got); i++ {
		if got[i].Cmp(want[i]) != 0 {
			t.Fatalf("field %d aliases first result", i)
		}
	}
}

func bhDecline(t *testing.T, state []int64, schedule [][][]int64, ticks int64) {
	t.Helper()
	if got, ok := Advance(state, schedule, ticks); ok || got != nil {
		t.Fatalf("ticks %d, expected nil and false", ticks)
	}
}

func TestBHSmallSchedules(t *testing.T) {
	rng := rand.New(rand.NewSource(18471))
	for trial := 0; trial < 320; trial++ {
		d, period := 1+rng.Intn(6), 1+rng.Intn(7)
		state := make([]int64, d)
		for i := range state {
			state[i] = int64(rng.Intn(43) - 21)
		}
		schedule := make([][][]int64, period)
		for k := range schedule {
			step := make([][]int64, d)
			for i := range step {
				row := make([]int64, d+1)
				for j := range row {
					row[j] = int64(rng.Intn(7) - 3)
				}
				if (trial+i+k)%11 == 0 {
					clear(row[:d])
				}
				step[i] = row
			}
			schedule[k] = step
		}
		ticks := int64(rng.Intn(53))
		bhRequire(t, state, schedule, ticks, bhLiteral(state, schedule, ticks))
	}
}

func TestBHSwapAndReset(t *testing.T) {
	state := []int64{-7, 13, -19}
	schedule := [][][]int64{
		{{0, 1, 0, 0}, {1, 0, 0, 0}, {1, -1, 1, 5}},
		{{0, 0, 0, -11}, {0, 0, -1, 2}, {0, 1, 1, 0}},
		{{1, 1, 0, 0}, {-1, 1, 0, 0}, {0, 0, 1, -3}},
	}
	for ticks := int64(0); ticks < 38; ticks++ {
		bhRequire(t, state, schedule, ticks, bhLiteral(state, schedule, ticks))
	}
	if state[0] != -7 || state[1] != 13 || state[2] != -19 || schedule[1][0][3] != -11 {
		t.Fatal("input mutation")
	}
}

func TestBHLongSchedule(t *testing.T) {
	const horizon int64 = 1000000000000000
	// A period adds 2 to x and the pre-period x plus 7 to y.
	// From x = -5 the y increments are 2, 4, 6 and so on.
	state := []int64{-5, 11}
	schedule := [][][]int64{
		{{1, 0, 3}, {0, 1, 0}},
		{{1, 0, 0}, {1, 1, 0}},
		{{1, 0, -1}, {0, 1, 4}},
	}
	for ticks := horizon - 2; ticks <= horizon; ticks++ {
		p := ticks / 3
		x := big.NewInt(2*p - 5)
		y := new(big.Int).Mul(big.NewInt(p), big.NewInt(p+1))
		y.Add(y, big.NewInt(11))
		if ticks%3 >= 1 {
			x.Add(x, big.NewInt(3))
		}
		if ticks%3 == 2 {
			y.Add(y, x)
		}
		if y.IsInt64() {
			t.Fatal("analytical total should exceed int64")
		}
		bhRequire(t, state, schedule, ticks, []*big.Int{x, y})
	}
	rotate := [][][]int64{{{0, 1, 0, 0}, {0, 0, 1, 0}, {1, 0, 0, 0}}}
	bhRequire(t, []int64{11, -7, 5}, rotate, horizon, []*big.Int{big.NewInt(-7), big.NewInt(5), big.NewInt(11)})
	reset := [][][]int64{{{0, 0, 23}, {0, 0, -8}}}
	bhRequire(t, state, reset, horizon, []*big.Int{big.NewInt(23), big.NewInt(-8)})
}

func TestBHDenseMaxDimensions(t *testing.T) {
	state := make([]int64, 16)
	schedule := make([][][]int64, 16)
	for i := range state {
		state[i] = -1000000
	}
	for k := range schedule {
		step := make([][]int64, 16)
		for i := range step {
			row := make([]int64, 17)
			for j := range row {
				row[j] = 1000000
			}
			row[16] = -1000000 + int64(k+i)
			step[i] = row
		}
		schedule[k] = step
	}
	for _, ticks := range []int64{1, 16, 31, 32, 33, 77, 133} {
		bhRequire(t, state, schedule, ticks, bhLiteral(state, schedule, ticks))
	}
}

func TestBHResetAfterWidePrefix(t *testing.T) {
	// Eight large updates require wide arithmetic, then a reset makes
	// every full period send its input to 7. Exercise both scratch buffers.
	schedule := make([][][]int64, 9)
	for i := 0; i < 8; i++ {
		schedule[i] = [][]int64{{-1000000, 1}}
	}
	schedule[8] = [][]int64{{0, 7}}
	initial := []int64{-999999}
	const horizon int64 = 1000000000000000
	for ticks := horizon - 8; ticks <= horizon; ticks++ {
		want := bhLiteral([]int64{7}, schedule, ticks%9)
		bhRequire(t, initial, schedule, ticks, want)
	}
}

func TestBHExactLimits(t *testing.T) {
	doubled := [][][]int64{{{2, 0}}}
	limit := new(big.Int).Lsh(big.NewInt(1), 4095)
	bhRequire(t, []int64{1}, doubled, 4095, []*big.Int{limit})
	// A larger field, a larger transform acting on zero, and a runaway job.
	bhDecline(t, []int64{2}, doubled, 4095)
	bhDecline(t, []int64{0}, doubled, 4096)
	bhDecline(t, []int64{1}, doubled, 1000000000000000)
	partial := [][][]int64{{{2, 0}}, {{1, 0}}}
	bhRequire(t, []int64{1}, partial, 8190, []*big.Int{limit})
	bhDecline(t, []int64{1}, partial, 8191)

	// A = 2I + N with N*N = 0 and N*(1,-1) = 0. The last dot products
	// exceed 4096 bits before cancellation, but both fields fit exactly.
	const c int64 = 900000
	cancel := [][][]int64{{{2 + c, c, 0}, {-c, 2 - c, 0}}}
	bhRequire(t, []int64{1, -1}, cancel, 4095, []*big.Int{limit, new(big.Int).Neg(limit)})
}
