package engine

import (
	"math/big"
	"math/rand"
	"slices"
	"testing"
)

// literal uses separate old and new rows and never composes two steps.
func literal(t *testing.T, start []int64, steps [][][]int64, ticks int64) []int64 {
	t.Helper()
	x, y := make([]big.Int, len(start)), make([]big.Int, len(start))
	for i, v := range start {
		x[i].SetInt64(v)
	}
	var factor, term big.Int
	for k := int64(0); k < ticks; k++ {
		for i, row := range steps[k%int64(len(steps))] {
			y[i].SetInt64(row[len(x)])
			for j, c := range row[:len(x)] {
				if c != 0 {
					term.Mul(factor.SetInt64(c), &x[j])
					y[i].Add(&y[i], &term)
				}
			}
			if !y[i].IsInt64() {
				t.Fatalf("unbounded test at step %d", k)
			}
		}
		x, y = y, x
	}
	out := make([]int64, len(start))
	for i := range x {
		out[i] = x[i].Int64()
	}
	return out
}

func requireResult(t *testing.T, start []int64, steps [][][]int64, ticks int64, want []int64) {
	t.Helper()
	before := slices.Clone(start)
	got, ok := Try(start, steps, ticks)
	if !ok || !slices.Equal(got, want) {
		t.Fatalf("after %d steps from %v got %v, ok=%v, want %v", ticks, before, got, ok, want)
	}
	got[0] ^= 1
	if !slices.Equal(start, before) {
		t.Fatal("input state changed or result aliased it")
	}
}

func TestLiteralSchedules(t *testing.T) {
	rng := rand.New(rand.NewSource(53172))
	for trial := 0; trial < 320; trial++ {
		kind := trial % 3
		d := 1 + rng.Intn(16)
		ticks := int64(70 + rng.Intn(115))
		if kind == 0 {
			// Even a dense row grows by at most a factor of twelve plus eight.
			d, ticks = 1+rng.Intn(6), int64(rng.Intn(12))
		} else if kind == 1 {
			d = 1 + rng.Intn(4)
		}
		start := make([]int64, d)
		for i := range start {
			start[i] = int64(rng.Intn(41) - 20)
		}
		steps := make([][][]int64, 1+trial%16)
		for k := range steps {
			rows := make([][]int64, d)
			for i := range rows {
				row := make([]int64, d+1)
				switch kind {
				case 0:
					for j := range row[:d] {
						row[j] = int64(rng.Intn(5) - 2)
					}
				case 1:
					row[i] = 1
					if i > 0 {
						row[i-1] = int64(rng.Intn(3) - 1)
					}
				case 2:
					row[rng.Intn(d)] = int64(rng.Intn(3) - 1)
				}
				row[d] = int64(rng.Intn(17) - 8)
				rows[i] = row
			}
			steps[k] = rows
		}
		requireResult(t, start, steps, ticks, literal(t, start, steps, ticks))
	}
}

func TestStepOrder(t *testing.T) {
	start := []int64{4, -3}
	steps := [][][]int64{
		{{0, 1, 2}, {1, 0, -1}},
		{{1, 1, 0}, {0, 0, -7}},
		{{-1, 0, 3}, {0, 1, 2}},
	}
	requireResult(t, start, steps, 0, []int64{4, -3})
	requireResult(t, start, steps, 1, []int64{-1, 3})
	requireResult(t, start, steps, 2, []int64{2, -7})
	requireResult(t, start, steps, 3, []int64{1, -5})
	requireResult(t, start, steps, 4, []int64{-3, 0})
	for i, step := range [][][]int64{
		{{0, 1, 2}, {1, 0, -1}},
		{{1, 1, 0}, {0, 0, -7}},
		{{-1, 0, 3}, {0, 1, 2}},
	} {
		for j, row := range step {
			if !slices.Equal(row, steps[i][j]) {
				t.Fatal("input schedule changed")
			}
		}
	}
}

func TestLongRuns(t *testing.T) {
	const horizon int64 = 1_000_000_000_000_000
	// At z=7 each period maps (x,y) to (y,x+2). Two periods add
	// two to both values. There is one trailing individual step.
	steps := [][][]int64{
		{{1, 0, 0, 3}, {0, 1, 0, 0}, {0, 0, 2, -7}},
		{{0, 1, 0, 0}, {1, 0, 0, 0}, {0, 0, 1, 0}},
		{{1, 0, 0, 0}, {0, 1, 0, -1}, {0, 0, 1, 0}},
	}
	requireResult(t, []int64{11, -3, 7}, steps, horizon,
		[]int64{333_333_333_333_332, 333_333_333_333_345, 7})

	// A reset makes the subsequent increment constant.
	requireResult(t, []int64{12, 900}, [][][]int64{{{1, 1, 0}, {0, 0, -4}}},
		horizon, []int64{912 - 4*(horizon-1), -4})
	// An unstable linear part can leave the input fixed.
	requireResult(t, []int64{1}, [][][]int64{{{1_000_000, -999_999}}},
		horizon, []int64{1})

	// A seven-cycle is longer than the initial displacement search.
	start := []int64{3, -6, 2, 17, 5, 23, -9}
	shift := make([][]int64, 7)
	want := make([]int64, 7)
	for i := range start {
		shift[i] = make([]int64, 8)
		shift[i][(i+1)%7], shift[i][7] = 1, 1
		want[i] = start[(i+int(horizon%7))%7] + horizon
	}
	requireResult(t, start, [][][]int64{shift}, horizon, want)

	// The same rotation with an unstable fixed coordinate makes matrix
	// powering fail after an earlier bit has already updated its copy.
	extended := make([][]int64, 8)
	for i, row := range shift {
		extended[i] = make([]int64, 9)
		copy(extended[i], row[:7])
		extended[i][8] = 1
	}
	extended[7] = []int64{0, 0, 0, 0, 0, 0, 0, 1_000_000, -999_999}
	requireResult(t, append(start, 1), [][][]int64{extended}, horizon, append(want, 1))

	// Reflecting about 1 and then 2 adds two. A complete period rotates
	// once and adds three. The last lone step rotates and adds one.
	first, second := make([][]int64, 7), make([][]int64, 7)
	for i := range start {
		first[i], second[i] = make([]int64, 8), make([]int64, 8)
		first[i][i], first[i][7] = -1, 2
		second[i][i], second[i][7] = -1, 4
		want[i] = start[(i+int((horizon/3+1)%7))%7] + horizon
	}
	requireResult(t, start, [][][]int64{shift, first, second}, horizon, want)
}

func TestShortRecovery(t *testing.T) {
	// Increasing increments prevent a displacement shortcut. Matrix
	// powers overflow in the fixed third coordinate, but a short literal
	// pass still gives the triangular number exactly.
	steps := [][][]int64{{{1, 1, 0, 0}, {0, 1, 0, 1}, {0, 0, 1_000_000, -999_999}}}
	requireResult(t, []int64{0, 0, 1}, steps, 200, []int64{19_900, 200, 1})
}

func TestBoundaries(t *testing.T) {
	doubling := [][][]int64{{{2, 0}}}
	requireResult(t, []int64{-1}, doubling, 63, []int64{-1 << 63})
	requireResult(t, []int64{0}, [][][]int64{{{2, 1}}}, 63, []int64{1<<63 - 1})
	for _, tc := range []struct {
		step  [][][]int64
		ticks int64
	}{
		{doubling, 63},
		{doubling, 1_000_000_000_000_000},
		{[][][]int64{{{1, 1_000_000}}}, 1_000_000_000_000_000},
	} {
		if got, ok := Try([]int64{1}, tc.step, tc.ticks); ok || got != nil {
			t.Fatalf("expected a decline at %d, got %v, ok=%v", tc.ticks, got, ok)
		}
	}
}

func TestCheckedArithmetic(t *testing.T) {
	values := []int64{low, low + 1, -1 << 32, -1 << 31, -2, -1, 0, 1, 2, 1 << 31, 1 << 32, high - 1, high}
	for _, a := range values {
		for _, b := range values {
			product := new(big.Int).Mul(big.NewInt(a), big.NewInt(b))
			for _, s := range values {
				want := new(big.Int).Add(product, big.NewInt(s))
				got, ok := plusProduct(s, a, b)
				if (ok && (!want.IsInt64() || got != want.Int64())) ||
					(!ok && product.IsInt64() && want.IsInt64()) {
					t.Fatalf("bad checked operation with sum %d and factors %d, %d", s, a, b)
				}
			}
		}
	}
}
