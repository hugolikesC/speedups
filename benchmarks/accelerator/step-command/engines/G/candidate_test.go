package engine

import (
	"math/big"
	"math/rand"
	"testing"
)

// The reference keeps the state separate from each newly evaluated row.
// It never constructs or multiplies a transformation matrix.
func literalG(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	current := make([]*big.Int, len(state))
	for i, v := range state {
		current[i] = big.NewInt(v)
	}
	for t := int64(0); t < ticks; t++ {
		step := schedule[t%int64(len(schedule))]
		next := make([]*big.Int, len(state))
		for i, row := range step {
			total := big.NewInt(row[len(state)])
			for j, x := range current {
				term := new(big.Int).Mul(big.NewInt(row[j]), x)
				total.Add(total, term)
			}
			next[i] = total
		}
		current = next
	}
	return current
}

func requireG(t *testing.T, state []int64, steps [][][]int64, ticks int64, want []*big.Int) []*big.Int {
	t.Helper()
	got, ok := Advance(state, steps, ticks)
	if !ok || len(got) != len(want) {
		t.Fatalf("ticks=%d state=%v expected %d fields, got %v ok=%v", ticks, state, len(want), got, ok)
	}
	for i, v := range got {
		if v == nil || v.Cmp(want[i]) != 0 {
			t.Fatalf("ticks=%d state=%v field=%d got %v, want %v", ticks, state, i, v, want[i])
		}
	}
	return got
}

func TestSmallSchedulesG(t *testing.T) {
	r := rand.New(rand.NewSource(530017))
	for trial := 0; trial < 384; trial++ {
		d, period := 1+r.Intn(6), 1+r.Intn(7)
		state := make([]int64, d)
		for i := range state {
			state[i] = int64(r.Intn(41) - 20)
		}
		schedule := make([][][]int64, period)
		for s := range schedule {
			schedule[s] = make([][]int64, d)
			for i := range schedule[s] {
				row := make([]int64, d+1)
				for j := range row {
					if trial%3 == 0 || r.Intn(4) != 0 {
						row[j] = int64(r.Intn(7) - 3)
					}
				}
				schedule[s][i] = row
			}
		}
		ticks := int64(r.Intn(39))
		requireG(t, state, schedule, ticks, literalG(state, schedule, ticks))
	}
}

func TestOrderingAndResetG(t *testing.T) {
	state := []int64{-8, 19}
	steps := [][][]int64{
		{{0, 1, 1}, {1, 0, -2}},
		{{-1, 0, 7}, {0, 0, -5}},
		{{1, -1, -4}, {-2, 1, 3}},
		{{0, 1, 0}, {1, 0, 0}},
	}
	for _, ticks := range []int64{0, 1, 2, 3, 4, 5, 7, 8, 9, 10, 11, 23, 42, 63} {
		requireG(t, state, steps, ticks, literalG(state, steps, ticks))
	}
	requireG(t, state, steps, 1, []*big.Int{big.NewInt(20), big.NewInt(-10)})
}

func TestSixteenStepsG(t *testing.T) {
	// A long prefix grows beyond a word and the last step resets it.
	state := []int64{-1000000}
	steps := make([][][]int64, 16)
	for i := range steps {
		steps[i] = [][]int64{{1000000, -17}}
	}
	steps[15] = [][]int64{{0, 9}}
	for _, ticks := range []int64{2, 15, 16, 17, 30, 31, 32, 33, 47, 48} {
		requireG(t, state, steps, ticks, literalG(state, steps, ticks))
	}
	// At one less than a multiple of sixteen, the last reset was 15 steps ago.
	want := literalG([]int64{9}, steps, 15)
	requireG(t, state, steps, 1000000000000000-1, want)
}

func TestAnalyticRemaindersG(t *testing.T) {
	// Each complete period sends (x,y) to (x+2,y+x+5).
	steps := [][][]int64{
		{{1, 0, 3}, {0, 1, 0}},
		{{1, 0, 0}, {1, 1, 0}},
		{{1, 0, -1}, {0, 1, 2}},
	}
	state := []int64{-7, 11}
	for _, ticks := range []int64{1000000000000000, 999999999999999, 999999999999998} {
		q, r := ticks/3, ticks%3
		x := -7 + 2*q
		y := new(big.Int).Mul(big.NewInt(q), big.NewInt(q-3))
		y.Add(y, big.NewInt(11))
		if r >= 1 {
			x += 3
		}
		if r == 2 {
			y.Add(y, big.NewInt(x))
		}
		if y.IsInt64() {
			t.Fatal("test needs a wide exact field")
		}
		requireG(t, state, steps, ticks, []*big.Int{big.NewInt(x), y})
	}
}

func TestDenseSharedRowsG(t *testing.T) {
	// Identical rows with alternating signs give a constant state after
	// the second step. Alias the input rows deliberately.
	state := make([]int64, 16)
	row := make([]int64, 17)
	step := make([][]int64, 16)
	want := make([]*big.Int, 16)
	for i := range state {
		row[i] = 1000000
		if i%2 != 0 {
			row[i] = -1000000
		}
		state[i] = row[i]
		step[i] = row
		want[i] = big.NewInt(17)
	}
	row[16] = 17
	schedule := [][][]int64{step}
	requireG(t, state, schedule, 1, literalG(state, schedule, 1))
	out := requireG(t, state, schedule, 1000000000000000, want)
	out[0].SetInt64(-1)
	if out[1].Cmp(want[1]) != 0 || state[0] != 1000000 || row[16] != 17 {
		t.Fatal("shared output or modified input")
	}
}

func TestBoundaryCancellationG(t *testing.T) {
	// The last dot product includes opposing terms of 1000000 * 2^4094.
	// Only the complete dot must fit. Both growing fields need 4096 bits.
	state := []int64{1, 1, 17}
	steps := [][][]int64{{
		{2, 0, 0, 0},
		{0, 2, 0, 0},
		{1000000, -1000000, 0, 0},
	}}
	power := new(big.Int).Lsh(big.NewInt(1), 4095)
	want := []*big.Int{power, power, big.NewInt(0)}
	out := requireG(t, state, steps, 4095, want)
	out[0].SetInt64(9)
	if out[1].Cmp(power) != 0 {
		t.Fatal("wide output fields share mutable storage")
	}
	requireG(t, state, steps, 4095, want)
}

func TestGrowthLimitG(t *testing.T) {
	doubling := [][][]int64{{{2, 0}}}
	for _, exponent := range []uint{62, 63, 64, 4095} {
		negative := new(big.Int).Lsh(big.NewInt(-1), exponent)
		requireG(t, []int64{-1}, doubling, int64(exponent), []*big.Int{negative})
	}
	for _, test := range []struct {
		start, ticks int64
		steps        [][][]int64
	}{
		{1, 1000000000000000, doubling},
		{0, 4096, doubling},                        // Oversized transformation, even at a zero input.
		{2, 4095, doubling},                        // Oversized state.
		{1, 8191, [][][]int64{{{2, 0}}, {{1, 0}}}}, // Oversized residual.
	} {
		if out, ok := Advance([]int64{test.start}, test.steps, test.ticks); ok || out != nil {
			t.Fatalf("expected decline at %d ticks", test.ticks)
		}
	}
}
