package engine

import (
	"math/big"
	"testing"
)

// Independent reference for short runs. Build each new vector from the
// previous vector, without forming any composite map.
func literalFields(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	v := make([]*big.Int, len(state))
	for i, x := range state {
		v[i] = big.NewInt(x)
	}
	for k := range ticks {
		step := schedule[k%int64(len(schedule))]
		next := make([]*big.Int, len(v))
		for i, row := range step {
			total := big.NewInt(row[len(v)])
			for j, x := range v {
				product := new(big.Int).Mul(x, big.NewInt(row[j]))
				total = new(big.Int).Add(total, product)
			}
			next[i] = total
		}
		v = next
	}
	return v
}

func requireFields(t *testing.T, state []int64, schedule [][][]int64, ticks int64, want []*big.Int) {
	t.Helper()
	got, ok := Advance(state, schedule, ticks)
	if !ok || len(got) != len(want) {
		t.Fatalf("ticks %d, expected %d results, got %d, accepted %v", ticks, len(want), len(got), ok)
	}
	for i, x := range got {
		if x == nil || x.Cmp(want[i]) != 0 {
			t.Fatalf("ticks %d, field %d, got %v, want %v", ticks, i, x, want[i])
		}
	}
}

func TestSmallSchedules(t *testing.T) {
	seed := int64(247)
	draw := func(n int64) int64 {
		seed = (48271 * seed) % 2147483647
		return seed % n
	}
	for trial := range 320 {
		d := 1 + int(draw(5))
		state := make([]int64, d)
		for i := range state {
			state[i] = draw(201) - 100
		}
		schedule := make([][][]int64, 1+draw(7))
		for k := range schedule {
			step := make([][]int64, d)
			for i := range step {
				row := make([]int64, d+1)
				if draw(5) != 0 {
					for j := range d {
						row[j] = draw(5) - 2
					}
				}
				row[d] = draw(17) - 8
				step[i] = row
			}
			schedule[k] = step
		}
		ticks := int64(trial % 81)
		requireFields(t, state, schedule, ticks, literalFields(state, schedule, ticks))
	}
}

func TestSimultaneousAndReset(t *testing.T) {
	state := []int64{7, -2}
	steps := [][][]int64{
		{{0, 1, 5}, {1, 0, -1}},
		{{0, 0, 4}, {-1, 2, 3}},
		{{1, -1, 0}, {0, 1, -2}},
	}
	requireFields(t, state, steps, 0, []*big.Int{big.NewInt(7), big.NewInt(-2)})
	requireFields(t, state, steps, 1, []*big.Int{big.NewInt(3), big.NewInt(6)})
	for _, ticks := range []int64{2, 3, 5, 6, 7, 8, 31, 32, 33} {
		requireFields(t, state, steps, ticks, literalFields(state, steps, ticks))
	}
	if state[0] != 7 || state[1] != -2 || steps[1][1][0] != -1 {
		t.Fatal("input was changed")
	}
}

func TestFullWidthSchedule(t *testing.T) {
	const d = 16
	v := make([]int64, d)
	steps := make([][][]int64, 16)
	for k := range steps {
		v[k] = 1_000_000
		steps[k] = make([][]int64, d)
		for i := range d {
			row := make([]int64, d+1)
			for j := range row {
				row[j] = 1_000_000 - int64(k+i+j)
			}
			steps[k][i] = row
		}
	}
	for _, ticks := range []int64{1, 64, 67} {
		requireFields(t, v, steps, ticks, literalFields(v, steps, ticks))
	}
}

func TestLongPeriods(t *testing.T) {
	const ticks int64 = 1_000_000_000_000_000
	// One period sends (x,y) to (x+3,y+3x+1). Starting at zero,
	// period i adds 9i+1 to y, followed by a single residual step.
	steps := [][][]int64{
		{{1, 0, 1}, {1, 1, 0}},
		{{1, 0, 0}, {2, 1, 0}},
		{{1, 0, 2}, {0, 1, -1}},
	}
	r := ticks / 3
	twicePairs := new(big.Int).Mul(big.NewInt(r), big.NewInt(r-1))
	pairs := new(big.Int).Rsh(twicePairs, 1)
	scaled := new(big.Int).Mul(big.NewInt(9), pairs)
	y := new(big.Int).Add(scaled, big.NewInt(4*r))
	requireFields(t, []int64{0, 0}, steps, ticks, []*big.Int{big.NewInt(ticks), y})

	// The second field returns to its initial value every two steps.
	steps = [][][]int64{{{1, 0, -1_000_000}, {0, -1, 5}}}
	x := new(big.Int).Mul(big.NewInt(-1_000_000), big.NewInt(ticks))
	requireFields(t, []int64{0, 13}, steps, ticks, []*big.Int{x, big.NewInt(13)})

	// Three signed rotations translate the fields by (-6, -6, 6).
	steps = [][][]int64{{{0, 1, 0, 2}, {0, 0, -1, -5}, {-1, 0, 0, 3}}}
	shift := 6 * r
	requireFields(t, []int64{7, -1, 4}, steps, ticks, []*big.Int{
		big.NewInt(1 - shift), big.NewInt(-9 - shift), big.NewInt(-4 + shift),
	})
}

func TestCancellationAtLimit(t *testing.T) {
	// Dividing this matrix by 255 gives an idempotent map. At exponent
	// 512 the largest entry is 4*255^512 (4096 bits), while one product
	// in the final square is 16*255^512 (4098 bits).
	steps := [][][]int64{{{1020, -765, 0}, {1020, -765, 0}}}
	state := []int64{1, 1}
	requireFields(t, state, steps, 512, literalFields(state, steps, 512))

	// Large opposing terms also cancel when applying a power to a state.
	steps = [][][]int64{{{1_000_000, -999_998, 0}, {1_000_000, -999_998, 0}}}
	boundary := new(big.Int).Lsh(big.NewInt(1), 4095)
	requireFields(t, state, steps, 4095, []*big.Int{boundary, boundary})
	got, ok := Advance(state, steps, 4095)
	if !ok || len(got) != 2 || got[0] == nil || got[1] == nil {
		t.Fatal("missing boundary result")
	}
	got[0].SetInt64(0)
	if got[1].Cmp(boundary) != 0 {
		t.Fatal("answer fields shared mutable storage")
	}
}

func TestDeclines(t *testing.T) {
	double := [][][]int64{{{2, 0}}}
	withResidual := [][][]int64{{{2, 0}}, {{1, 0}}}
	for _, c := range []struct {
		state []int64
		steps [][][]int64
		ticks int64
	}{
		{[]int64{1}, double, 1_000_000_000_000_000},
		{[]int64{0}, double, 4096},       // oversized power, even for a zero state
		{[]int64{-2}, double, 4095},      // oversized state, powers still fit
		{[]int64{1}, withResidual, 8191}, // oversized on the last literal step
	} {
		got, ok := Advance(c.state, c.steps, c.ticks)
		if ok || got != nil {
			t.Fatalf("expected clean decline at %d ticks", c.ticks)
		}
	}
}
