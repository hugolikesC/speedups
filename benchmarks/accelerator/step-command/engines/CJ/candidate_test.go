package engine

import (
	"math/big"
	"math/rand"
	"slices"
	"testing"
)

// Literal, exact steps for tiny horizons only. Each row reads the entire
// previous state, independent of the implementation's buffers and shortcuts.
func literalReference(state []int64, schedule [][][]int64, ticks int64) []big.Int {
	prev := make([]big.Int, len(state))
	for i, x := range state {
		prev[i].SetInt64(x)
	}
	for tick := int64(0); tick < ticks; tick++ {
		step := schedule[tick%int64(len(schedule))]
		next := make([]big.Int, len(prev))
		for i, row := range step {
			next[i].SetInt64(row[len(prev)])
			var product big.Int
			for j := range prev {
				if row[j] != 0 {
					product.SetInt64(row[j])
					product.Mul(&product, &prev[j])
					next[i].Add(&next[i], &product)
				}
			}
		}
		prev = next
	}
	return prev
}

func requireResult(t *testing.T, state []int64, schedule [][][]int64, ticks int64, want []int64) {
	t.Helper()
	original := slices.Clone(state)
	copyOfSteps := make([][][]int64, len(schedule))
	for i, step := range schedule {
		copyOfSteps[i] = make([][]int64, len(step))
		for j, row := range step {
			copyOfSteps[i][j] = slices.Clone(row)
		}
	}
	got, ok := Try(state, schedule, ticks)
	if !ok || !slices.Equal(got, want) {
		t.Fatalf("initial %v schedule %v ticks %d got %v with ok=%t want %v", state, schedule, ticks, got, ok, want)
	}
	// Writing a returned value must never affect either input.
	if got[0] == 0 {
		got[0] = 1
	} else {
		got[0] = 0
	}
	if !slices.Equal(state, original) {
		t.Fatal("state changed")
	}
	for i, step := range schedule {
		for j, row := range step {
			if !slices.Equal(row, copyOfSteps[i][j]) {
				t.Fatal("schedule changed")
			}
		}
	}
}

func compareLiteral(t *testing.T, state []int64, schedule [][][]int64, ticks int64) {
	t.Helper()
	exact := literalReference(state, schedule, ticks)
	want := make([]int64, len(state))
	for i := range exact {
		if !exact[i].IsInt64() {
			t.Fatal("small reference exceeded its design bound")
		}
		want[i] = exact[i].Int64()
	}
	requireResult(t, state, schedule, ticks, want)
}

func TestSmallSchedules(t *testing.T) {
	rng := rand.New(rand.NewSource(5307))
	for trial := 0; trial < 380; trial++ {
		// At most five fields and eighteen steps, all weights in [-1,1].
		d := 1 + rng.Intn(5)
		state := make([]int64, d)
		for i := range state {
			state[i] = int64(rng.Intn(41) - 20)
		}
		schedule := make([][][]int64, 1+rng.Intn(5))
		for p := range schedule {
			step := make([][]int64, d)
			for i := range step {
				row := make([]int64, d+1)
				if rng.Intn(8) != 0 {
					for j := 0; j < d; j++ {
						row[j] = int64(rng.Intn(3) - 1)
					}
				}
				row[d] = int64(rng.Intn(11) - 5)
				step[i] = row
			}
			schedule[p] = step
		}
		compareLiteral(t, state, schedule, int64(trial%19))
	}
}

func TestSignedCopiesAndResets(t *testing.T) {
	rng := rand.New(rand.NewSource(5419))
	for trial := 0; trial < 48; trial++ {
		d := 1 + trial%16
		state := make([]int64, d)
		for i := range state {
			state[i] = int64(rng.Intn(2000001) - 1000000)
		}
		schedule := make([][][]int64, 1+(trial*7)%16)
		for p := range schedule {
			step := make([][]int64, d)
			for i := range step {
				row := make([]int64, d+1)
				if rng.Intn(6) != 0 {
					row[rng.Intn(d)] = int64(1 - 2*rng.Intn(2))
				}
				row[d] = int64(rng.Intn(2000001) - 1000000)
				step[i] = row
			}
			schedule[p] = step
		}
		compareLiteral(t, state, schedule, int64(97+trial))
	}
}

func TestPeriodOrder(t *testing.T) {
	state := []int64{7, -2}
	schedule := [][][]int64{
		{{0, 1, 3}, {1, 0, -1}},
		{{0, 1, 5}, {1, 0, -2}},
		{{1, 0, -3}, {0, 1, 2}},
	}
	requireResult(t, state, schedule, 0, state)
	requireResult(t, state, schedule, 1, []int64{1, 6})
	for _, k := range []int64{2, 3, 4, 8, 14, 15, 16, 17, 18, 19, 20, 37, 61} {
		compareLiteral(t, state, schedule, k)
	}
	// One period adds (1,3). One extra first step swaps the fields.
	const h int64 = 1_000_000_000_000_000
	q := h / 3
	requireResult(t, state, schedule, h, []int64{3*q + 1, q + 6})
}

func TestLongAffineSchedules(t *testing.T) {
	const h int64 = 1_000_000_000_000_000
	// A reset followed by alternating displacement, one unit per two steps.
	reset := [][][]int64{{{0, 1, 0, 3}, {1, 0, 0, -2}, {0, 0, 0, -5}}}
	requireResult(t, []int64{8, 5, 99}, reset, h, []int64{8 + h/2, 5 + h/2, -5})

	// The diagonal remains invariant despite an expanding direction.
	dense := [][][]int64{{{1000000, -999999, 1}, {1, 0, 1}}}
	requireResult(t, []int64{5, 5}, dense, h, []int64{h + 5, h + 5})

	// A thirteen-slot rotation forces the general powering path.
	const d = 13
	state := make([]int64, d)
	rotate := make([][]int64, d)
	want := make([]int64, d)
	for i := range state {
		state[i] = int64(i*i - 7)
		rotate[i] = make([]int64, d+1)
		rotate[i][(i+1)%d] = 1
		rotate[i][d] = 1
	}
	for i := range want {
		want[i] = state[(i+int(h%d))%d] + h
	}
	requireResult(t, state, [][][]int64{rotate}, h, want)
}

func TestTriangularResidual(t *testing.T) {
	// One full period adds 2 to x and adds the old x plus 3 to y.
	schedule := [][][]int64{
		{{1, 0, 2}, {1, 1, 0}},
		{{1, 0, 0}, {0, 1, 3}},
	}
	state := []int64{4, -7}
	const q int64 = 123456789
	x := 4 + 2*q
	y := -7 + 7*q + q*(q-1)
	requireResult(t, state, schedule, 2*q, []int64{x, y})
	requireResult(t, state, schedule, 2*q+1, []int64{x + 2, y + x})
}

func TestBoundedTrajectory(t *testing.T) {
	// The first coordinate stays zero even as its coefficient overflows
	// during squaring. The other two coordinates have no short cycle.
	step := [][][]int64{{{1000000, 0, 0, 0}, {0, 1, 1, 0}, {0, 0, 1, 1}}}
	for _, ticks := range []int64{6, 7, 32, 127, 256} {
		compareLiteral(t, []int64{0, 0, 1}, step, ticks)
	}
}

func TestDenseWideRows(t *testing.T) {
	// The first step reaches a trillion in every field. Alternating
	// coefficients keep every second-step partial sum representable.
	state := make([]int64, 16)
	scale, total := make([][]int64, 16), make([][]int64, 16)
	for i := range state {
		state[i] = 1000000
		scale[i], total[i] = make([]int64, 17), make([]int64, 17)
		scale[i][i] = 1000000
		for j := range state {
			total[i][j] = int64(1-2*(j%2)) * 1000000
		}
		total[i][16] = int64(i) - 8
	}
	schedule := [][][]int64{scale, total}
	compareLiteral(t, state, schedule, 2)
	for i := range state {
		total[15][i] = 1000000
	}
	if got, ok := Try(state, schedule, 2); ok || got != nil {
		t.Fatal("wide sum exceeded the signed range")
	}
}

func TestOverflowAndExtremes(t *testing.T) {
	const h int64 = 1_000_000_000_000_000
	// Every whole period increments the first counter and resets the
	// second. The last unpaired step produces an oversized second field.
	residual := [][][]int64{
		{{1, 0, 1}, {1000000, 0, 0}},
		{{1, 0, 0}, {0, 0, 0}},
	}
	if got, ok := Try([]int64{0, 0}, residual, h-1); ok || got != nil {
		t.Fatal("partial period overflow was missed")
	}
	doubling := [][][]int64{{{2, 0}}}
	requireResult(t, []int64{0}, doubling, h, []int64{0})
	requireResult(t, []int64{1}, doubling, 62, []int64{1 << 62})
	requireResult(t, []int64{-1}, doubling, 63, []int64{-1 << 63})
	for _, example := range []struct {
		start, factor, offset, ticks int64
	}{
		{1, 2, 0, 63},
		{1, 2, 0, h},
		{-1, 2, 0, 64},
		{1, -2, 0, 64},
		{1000000, 1000000, 0, 3},
		{0, 1, 1000000, h},
	} {
		step := [][][]int64{{{example.factor, example.offset}}}
		got, ok := Try([]int64{example.start}, step, example.ticks)
		if ok || got != nil {
			t.Fatalf("expected a clean decline for %+v, got %v and %t", example, got, ok)
		}
	}
}

func TestArithmeticBoundaries(t *testing.T) {
	values := []int64{-1 << 63, -1<<63 + 1, -1 << 39, -3037000500, -1 << 31,
		-2, -1, 0, 1, 2, 1<<31 - 1, 3037000499, 3037000500, 1 << 39, 1<<63 - 1}
	for _, a := range values {
		for _, b := range values {
			x, y := big.NewInt(a), big.NewInt(b)
			sum := new(big.Int).Add(x, y)
			if v, ok := checkedAdd(a, b); ok != sum.IsInt64() || ok && v != sum.Int64() {
				t.Fatalf("bad addition %d + %d", a, b)
			}
			diff := new(big.Int).Sub(x, y)
			if v, ok := checkedSub(a, b); ok != diff.IsInt64() || ok && v != diff.Int64() {
				t.Fatalf("bad subtraction %d - %d", a, b)
			}
			product := new(big.Int).Mul(x, y)
			for _, s := range []int64{-1 << 63, -1, 0, 1, 1<<63 - 1} {
				want := new(big.Int).Add(big.NewInt(s), product)
				v, ok := addProduct(s, a, b)
				if ok && (!want.IsInt64() || want.Int64() != v) {
					t.Fatalf("wrong result for %d + %d * %d", s, a, b)
				}
				if !ok && want.IsInt64() && (product.IsInt64() || a == -1 || b == -1) {
					t.Fatalf("unnecessary decline for %d + %d * %d", s, a, b)
				}
			}
		}
	}
}
