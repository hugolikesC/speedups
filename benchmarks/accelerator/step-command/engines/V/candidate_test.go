package engine

import (
	"math/big"
	"math/rand"
	"slices"
	"testing"
)

// literalAdvance is used only for short schedules. Each tick allocates a
// new vector and evaluates one row at a time from the previous vector.
func literalAdvance(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	current := make([]*big.Int, len(state))
	for i, value := range state {
		current[i] = big.NewInt(value)
	}
	for tick := int64(0); tick < ticks; tick++ {
		next := make([]*big.Int, len(state))
		for i, row := range schedule[tick%int64(len(schedule))] {
			total := big.NewInt(row[len(state)])
			for j, value := range current {
				term := new(big.Int).Mul(big.NewInt(row[j]), value)
				total.Add(total, term)
			}
			next[i] = total
		}
		current = next
	}
	return current
}

func requireAdvance(t *testing.T, state []int64, schedule [][][]int64, ticks int64, want []*big.Int) {
	t.Helper()
	got, ok := Advance(state, schedule, ticks)
	if !ok || len(got) != len(state) {
		t.Fatalf("advance declined or returned the wrong dimension at %d ticks for %v and %v", ticks, state, schedule)
	}
	for i, expected := range want {
		if got[i] == nil || got[i].Cmp(expected) != 0 {
			t.Fatalf("at %d ticks field %d got %v, want %v for %v and %v", ticks, i, got[i], expected, state, schedule)
		}
	}
}

func checkLiteral(t *testing.T, state []int64, schedule [][][]int64, ticks int64) {
	t.Helper()
	before := slices.Clone(state)
	rows := make([][]int64, 0, len(schedule)*len(state))
	for _, step := range schedule {
		for _, row := range step {
			rows = append(rows, slices.Clone(row))
		}
	}
	requireAdvance(t, state, schedule, ticks, literalAdvance(state, schedule, ticks))
	if !slices.Equal(state, before) {
		t.Fatal("input state changed")
	}
	for i, step := range schedule {
		if len(step) != len(state) {
			t.Fatal("step shape changed")
		}
		for j, row := range step {
			if !slices.Equal(row, rows[i*len(state)+j]) {
				t.Fatal("input schedule changed")
			}
		}
	}
}

func TestAdvanceSmallSchedules(t *testing.T) {
	rng := rand.New(rand.NewSource(91473))
	for trial := 0; trial < 320; trial++ {
		d := 1 + rng.Intn(6)
		state := make([]int64, d)
		for i := range state {
			state[i] = int64(rng.Intn(101) - 50)
		}
		schedule := make([][][]int64, 1+rng.Intn(9))
		for p := range schedule {
			schedule[p] = make([][]int64, d)
			for i := range state {
				row := make([]int64, d+1)
				if rng.Intn(5) != 0 {
					for j := range state {
						row[j] = int64(rng.Intn(5) - 2)
					}
				}
				row[d] = int64(rng.Intn(23) - 11)
				schedule[p][i] = row
			}
		}
		checkLiteral(t, state, schedule, int64(37*trial%89))
	}
}

func TestAdvanceSimultaneousAndReset(t *testing.T) {
	state := []int64{-5, 13, 7}
	schedule := [][][]int64{
		{{0, 1, 0, 0}, {0, 0, 1, 0}, {1, 0, 0, 0}},
		{{0, 0, 0, -8}, {-1, 1, 0, 0}, {1, 0, -2, 4}},
		{{1, 0, -1, 2}, {0, -1, 0, 5}, {0, 0, 0, 0}},
	}
	for _, ticks := range []int64{0, 1, 2, 3, 4, 6, 7, 8, 37, 62} {
		checkLiteral(t, state, schedule, ticks)
	}
}

func TestAdvanceFullDimensions(t *testing.T) {
	state := make([]int64, 16)
	schedule := make([][][]int64, 16)
	for i := range state {
		state[i] = int64(i*1000 - 6500)
	}
	for p := range schedule {
		schedule[p] = make([][]int64, 16)
		for i := range state {
			row := make([]int64, 17)
			row[(i+p+1)%16] = -1
			row[(i+p+4)%16] = 2
			row[16] = int64(p - i)
			schedule[p][i] = row
		}
	}
	for _, ticks := range []int64{15, 16, 17, 32, 33, 77} {
		checkLiteral(t, state, schedule, ticks)
	}
}

func TestAdvanceLongClosedForms(t *testing.T) {
	const ticks int64 = 1_000_000_000_000_000
	// Each complete period adds (2, -6). One swap and increment remain.
	schedule := [][][]int64{
		{{0, 1, 1}, {1, 0, 0}},
		{{1, 0, -4}, {0, 1, 2}},
		{{0, 1, 0}, {1, 0, -3}},
	}
	const periods = ticks / 3
	requireAdvance(t, []int64{-7, 12}, schedule, ticks,
		[]*big.Int{big.NewInt(13 - 6*periods), big.NewInt(-7 + 2*periods)})

	// The old counter contributes 0 through ticks-1 to the total.
	triangle := new(big.Int).Mul(big.NewInt(ticks), big.NewInt(ticks-1))
	triangle.Rsh(triangle, 1)
	requireAdvance(t, []int64{0, 0}, [][][]int64{{{1, 0, 1}, {1, 1, 0}}}, ticks,
		[]*big.Int{big.NewInt(ticks), triangle})
}

func TestAdvanceCancellationAtLimit(t *testing.T) {
	// Equal fields double. The opposing products exceed the field limit
	// in the last matrix application and in the last literal step below.
	doubled := [][]int64{{1000000, -999998, 0}, {1000000, -999998, 0}}
	identity := [][]int64{{1, 0, 0}, {0, 1, 0}}
	edge := new(big.Int).Lsh(big.NewInt(1), 4095)
	want := []*big.Int{edge, edge}
	requireAdvance(t, []int64{1, 1}, [][][]int64{doubled}, 4095, want)
	requireAdvance(t, []int64{1, 1}, [][][]int64{doubled, identity}, 8189, want)
	requireAdvance(t, []int64{-1}, [][][]int64{{{2, 0}}}, 4095,
		[]*big.Int{new(big.Int).Neg(edge)})
}

func TestAdvanceGrowthRefusal(t *testing.T) {
	double := [][]int64{{2, 0}}
	for _, tc := range []struct {
		start int64
		steps [][][]int64
		ticks int64
	}{
		{2, [][][]int64{double}, 4095},           // State overflows the bit budget.
		{0, [][][]int64{double}, 4096},           // The transformation alone grows.
		{1, [][][]int64{double, {{1, 0}}}, 8191}, // The tail crosses the limit.
		{1, [][][]int64{double}, 1_000_000_000_000_000},
	} {
		if got, ok := Advance([]int64{tc.start}, tc.steps, tc.ticks); ok || got != nil {
			t.Fatalf("expected refusal for %d ticks from %d", tc.ticks, tc.start)
		}
	}
}
