package engine

import (
	"math/big"
	"testing"
)

// literalUpdates makes a new state on every tick. Only small tests use it.
func literalUpdates(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	values := make([]*big.Int, len(state))
	for i, x := range state {
		values[i] = big.NewInt(x)
	}
	for timeIndex := int64(0); timeIndex < ticks; timeIndex++ {
		step := schedule[timeIndex%int64(len(schedule))]
		next := make([]*big.Int, len(state))
		for i, row := range step {
			sum := big.NewInt(row[len(state)])
			for j, x := range values {
				term := new(big.Int).Mul(big.NewInt(row[j]), x)
				sum.Add(sum, term)
			}
			next[i] = sum
		}
		values = next
	}
	return values
}

func requireExactFields(t *testing.T, state []int64, schedule [][][]int64, ticks int64, want []*big.Int) {
	t.Helper()
	got, ok := Advance(state, schedule, ticks)
	if !ok || len(got) != len(want) {
		t.Fatalf("unexpected refusal or length at %d ticks with %d fields and %d steps", ticks, len(state), len(schedule))
	}
	for i, value := range got {
		if value == nil || value.Cmp(want[i]) != 0 {
			t.Fatalf("tick %d field %d got %v, want %v", ticks, i, value, want[i])
		}
	}
}

func TestSmallScheduleProducts(t *testing.T) {
	seed := int64(41351)
	pick := func(n int64) int64 {
		seed = (seed * 48271) % 2147483647
		return seed % n
	}
	for trial := 0; trial < 320; trial++ {
		d, length := 1+int(pick(6)), 1+trial%16
		if trial%64 == 0 {
			d, length = 16, 16
		}
		state := make([]int64, d)
		for i := range state {
			state[i] = pick(31) - 15
		}
		schedule := make([][][]int64, length)
		for s := range schedule {
			step := make([][]int64, d)
			for i := range step {
				row := make([]int64, d+1)
				switch (trial + i + s) % 7 {
				case 0:
					// Constant reset.
				case 1:
					row[(i+1)%d] = -1
				default:
					for j := 0; j < d; j++ {
						row[j] = pick(5) - 2
					}
				}
				row[d] = pick(17) - 8
				step[i] = row
			}
			schedule[s] = step
		}
		ticks := int64((37*trial + trial/7) % 84)
		want := literalUpdates(state, schedule, ticks)
		requireExactFields(t, state, schedule, ticks, want)
	}
}

func TestOldValuesAndPartialPeriods(t *testing.T) {
	state := []int64{2, 7, -1}
	schedule := [][][]int64{
		{{0, 1, 0, 1}, {1, 0, 0, -3}, {0, 0, 0, 19}},
		{{-1, 1, 0, 0}, {0, 0, 1, 4}, {1, -1, 0, 4}},
		{{0, 0, 1, 0}, {0, -1, 0, 0}, {1, 0, 0, -6}},
	}
	requireExactFields(t, state, schedule, 1, []*big.Int{big.NewInt(8), big.NewInt(-1), big.NewInt(19)})
	for _, ticks := range []int64{0, 2, 3, 4, 31, 32, 33, 34, 35, 65, 100, 101} {
		requireExactFields(t, state, schedule, ticks, literalUpdates(state, schedule, ticks))
	}
	if state[0] != 2 || state[1] != 7 || state[2] != -1 || schedule[0][2][3] != 19 {
		t.Fatal("input modified")
	}
}

func TestLongSchedulePrefix(t *testing.T) {
	const ticks int64 = 1_000_000_000_000_000
	schedule := [][][]int64{
		{{1, 0, 3}, {1, 1, 0}},
		{{1, 0, -1}, {0, 1, 5}},
		{{1, 0, 1}, {0, 1, -3}},
	}
	// One complete period adds 3 to x and the old x plus 2 to y.
	// The single remaining step adds the current x to y, then 3 to x.
	q := ticks / 3
	x := -7 + 3*q
	y := new(big.Int).Mul(big.NewInt(q), big.NewInt(q-1))
	y.Quo(y, big.NewInt(2))
	y.Mul(y, big.NewInt(3))
	y.Add(y, big.NewInt(9-5*q+x))
	requireExactFields(t, []int64{-7, 9}, schedule, ticks, []*big.Int{big.NewInt(x + 3), y})

	negative := new(big.Int).Mul(big.NewInt(-1000000), big.NewInt(ticks))
	requireExactFields(t, []int64{0}, [][][]int64{{{1, -1000000}}}, ticks, []*big.Int{negative})
}

func TestCancellationBeforeLimit(t *testing.T) {
	// The period replaces both coordinates by twice the old second one.
	// Each product in the final subtraction exceeds 4096 bits, but their
	// difference is zero and the other result is exactly 4096 bits.
	schedule := [][][]int64{
		{{1000000, -1000000, 0}, {0, 1, 0}},
		{{0, 2, 0}, {0, 2, 0}},
	}
	edge := new(big.Int).Lsh(big.NewInt(1), 4095)
	requireExactFields(t, []int64{1, 1}, schedule, 8191, []*big.Int{big.NewInt(0), edge})
}

func TestGrowthRefusals(t *testing.T) {
	double := [][][]int64{{{2, 0}}}
	edge := new(big.Int).Lsh(big.NewInt(-1), 4095)
	requireExactFields(t, []int64{-1}, double, 4095, []*big.Int{edge})
	for _, test := range []struct {
		initial int64
		ticks   int64
	}{
		{2, 4095}, // State is too wide although the required powers fit.
		{1, 4096},
		{0, 4096}, // Transformation is too wide even on a fixed state.
		{1, 1_000_000_000_000_000},
	} {
		if got, ok := Advance([]int64{test.initial}, double, test.ticks); ok || got != nil {
			t.Fatalf("failed to refuse initial %d and ticks %d", test.initial, test.ticks)
		}
	}
	partial := [][][]int64{{{2, 0}}, {{1, 0}}}
	if got, ok := Advance([]int64{1}, partial, 8191); ok || got != nil {
		t.Fatal("failed to refuse oversized final prefix")
	}
}

func TestSeparateOutputStorage(t *testing.T) {
	state := []int64{3, -1}
	schedule := [][][]int64{{{1, 0, 1}, {1, 0, 1}}}
	const ticks int64 = 1_000_000_000_000_000
	got, ok := Advance(state, schedule, ticks)
	if !ok || len(got) != 2 || got[0] == nil || got[1] == nil {
		t.Fatal("expected two independent fields")
	}
	want := big.NewInt(ticks + 3)
	got[0].SetInt64(-5)
	if got[1].Cmp(want) != 0 {
		t.Fatal("changing one returned field changed another")
	}
	requireExactFields(t, state, schedule, ticks, []*big.Int{want, want})
}
