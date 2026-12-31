package engine

import (
	"math/big"
	"testing"
)

// Use a separate integer for every input and output of each short step.
func literal(state []int64, schedule [][][]int64, ticks int64) []big.Int {
	if ticks > 128 {
		panic("literal reference is for short checks only")
	}
	d := len(state)
	x := make([]big.Int, d)
	for i, v := range state {
		x[i].SetInt64(v)
	}
	for tick := int64(0); tick < ticks; tick++ {
		next := make([]big.Int, d)
		for i, row := range schedule[tick%int64(len(schedule))] {
			for j, coefficient := range row[:d] {
				if coefficient != 0 {
					var factor, term big.Int
					factor.SetInt64(coefficient)
					term.Mul(&factor, &x[j])
					next[i].Add(&next[i], &term)
				}
			}
			next[i].Add(&next[i], big.NewInt(row[d]))
		}
		x = next
	}
	return x
}

func expect(t *testing.T, state []int64, schedule [][][]int64, ticks int64, want []int64) {
	t.Helper()
	got, ok := Try(state, schedule, ticks)
	if !ok || len(got) != len(want) {
		t.Fatalf("unexpected decline or size at %d steps for %v and %v", ticks, state, schedule)
	}
	for i, v := range want {
		if got[i] != v {
			t.Fatalf("after %d steps got %v, want %v for %v and %v", ticks, got, want, state, schedule)
		}
	}
}

func TestBoundedSchedules(t *testing.T) {
	seed := int64(70517)
	draw := func(n int64) int64 {
		seed = seed * 48271 % 2147483647
		return seed % n
	}
	for trial := 0; trial < 480; trial++ {
		d := 1 + trial%16
		p := 1 + (trial/16)%16
		ticks := int64((trial*29 + trial/17) % 115)
		dense := trial >= 320
		if dense {
			// Absolute row sums at most four, with at most 18 steps.
			d = 1 + trial%4
			p = 1 + (trial/4)%5
			ticks = int64(trial % 19)
		}
		state := make([]int64, d)
		for i := range state {
			state[i] = draw(41) - 20
		}
		schedule := make([][][]int64, p)
		for h := range schedule {
			schedule[h] = make([][]int64, d)
			for i := range schedule[h] {
				row := make([]int64, d+1)
				row[d] = draw(15) - 7
				if dense {
					for j := 0; j < d; j++ {
						row[j] = draw(3) - 1
					}
				} else if draw(10) != 0 {
					row[draw(int64(d))] = 2*draw(2) - 1
				}
				schedule[h][i] = row
			}
		}
		exact := literal(state, schedule, ticks)
		want := make([]int64, d)
		for i := range exact {
			if !exact[i].IsInt64() {
				t.Fatal("unbounded small case")
			}
			want[i] = exact[i].Int64()
		}
		expect(t, state, schedule, ticks, want)
	}
}

func TestSimultaneousAndIndependent(t *testing.T) {
	input := []int64{7, -3}
	steps := [][][]int64{
		{{0, 1, 0}, {1, 0, 0}},
		{{0, 0, -9}, {2, -1, 2}},
	}
	expect(t, input, steps, 0, []int64{7, -3})
	expect(t, input, steps, 1, []int64{-3, 7})
	expect(t, input, steps, 2, []int64{-9, -11})
	expect(t, input, steps, 3, []int64{-11, -9})
	for _, ticks := range []int64{0, 1, 23} {
		out, ok := Try(input, steps, ticks)
		if !ok {
			t.Fatal("declined bounded swap and reset")
		}
		out[0] = 500
		if input[0] != 7 || input[1] != -3 || steps[0][0][0] != 0 || steps[1][1][0] != 2 {
			t.Fatal("modified input storage")
		}
	}
}

func TestLongRuns(t *testing.T) {
	const n int64 = 1_000_000_000_000_000
	// Each full period adds (-1,2). One final swap follows at n.
	translate := [][][]int64{
		{{0, 1, 0}, {1, 0, 0}},
		{{1, 0, 2}, {0, 1, -1}},
		{{0, 1, 0}, {1, 0, 0}},
	}
	expect(t, []int64{3, -5}, translate, n, []int64{-5 + 2*(n/3), 3 - n/3})

	// A period gives (y+5,z+3,x+7). Three periods add 15 everywhere.
	// n is one more than a multiple of nine, leaving just the rotation.
	rotate := [][][]int64{
		{{0, 1, 0, 0}, {0, 0, 1, 0}, {1, 0, 0, 0}},
		{{1, 0, 0, 5}, {0, 1, 0, 5}, {0, 0, 1, 5}},
		{{1, 0, 0, 0}, {0, 1, 0, -2}, {0, 0, 1, 2}},
	}
	bump := 15 * (n / 9)
	expect(t, []int64{3, 9, -4}, rotate, n, []int64{9 + bump, -4 + bump, 3 + bump})

	flip := [][][]int64{{{-1, 3}}}
	expect(t, []int64{12}, flip, n, []int64{12})
	expect(t, []int64{12}, flip, n-1, []int64{-9})
	expect(t, []int64{6}, [][][]int64{{{0, -13}}}, n, []int64{-13})

	// Two applications add three to each active field. The unused
	// coordinate stays zero even though its matrix powers grow rapidly.
	alternate := [][][]int64{{
		{0, 1, 0, 4}, {1, 0, 0, -1}, {0, 0, 1000000, 0},
	}}
	pairs := 3 * ((n - 1) / 2)
	expect(t, []int64{3, 10, 0}, alternate, n-1, []int64{14 + pairs, 2 + pairs, 0})

	// This rotation goes beyond the short trace. Its offsets sum to
	// five, so every five steps add five to each field.
	five := [][][]int64{{
		{0, 1, 0, 0, 0, 3}, {0, 0, 1, 0, 0, 1}, {0, 0, 0, 1, 0, -2},
		{0, 0, 0, 0, 1, 4}, {1, 0, 0, 0, 0, -1},
	}}
	expect(t, []int64{3, 19, -6, 1, 4}, five, n, []int64{n + 3, n + 19, n - 6, n + 1, n + 4})

	// The map grows rapidly elsewhere but fixes this state exactly.
	fixed := [][][]int64{{{1000000, -999999, 0}, {0, 1, 0}}}
	expect(t, []int64{713, 713}, fixed, n, []int64{713, 713})

	const k int64 = 4_000_000_000
	triangle := [][][]int64{{{1, 1, 0}, {0, 1, 1}}}
	expect(t, []int64{0, 0}, triangle, k, []int64{(k / 2) * (k - 1), k})
}

func TestCheckedLimits(t *testing.T) {
	// The total displacement is 2^63. A starting value of -1 makes
	// the answer fit, and a starting value of zero does not.
	advance := [][][]int64{{{1, 1 << 14}}}
	expect(t, []int64{-1}, advance, 1<<49, []int64{1<<63 - 1})
	if got, ok := Try([]int64{0}, advance, 1<<49); ok || got != nil {
		t.Fatal("accepted a displacement outside the signed range")
	}

	// The step count is small enough for a direct retry after squaring
	// overflows in the third field. The earlier counters must be restored.
	spare := [][][]int64{{
		{1, 1, 0, 0}, {0, 1, 0, 1}, {0, 0, 1000000, 0},
	}}
	expect(t, []int64{0, 0, 0}, spare, 63, []int64{1953, 63, 0})

	double := [][][]int64{{{2, 0}}}
	expect(t, []int64{-1}, double, 63, []int64{-1 << 63})
	expect(t, []int64{0}, [][][]int64{{{2, 1}}}, 63, []int64{1<<63 - 1})
	for _, n := range []int64{63, 64, 1_000_000_000_000_000} {
		if got, ok := Try([]int64{1}, double, n); ok || got != nil {
			t.Fatalf("failed to decline 2 raised to %d", n)
		}
	}
}

func TestSignedProductsAndSums(t *testing.T) {
	limits := []int64{-1 << 63, -1<<63 + 1, -1 << 32, -1 << 31, -3, -1, 0, 1, 3, 1<<31 - 1, 1 << 31, 1 << 32, 1<<63 - 1}
	for _, a := range limits {
		for _, b := range limits {
			var product big.Int
			product.Mul(big.NewInt(a), big.NewInt(b))
			for _, s := range limits {
				var exact big.Int
				exact.Add(&product, big.NewInt(s))
				got, ok := include(s, a, b)
				if ok && (!exact.IsInt64() || got != exact.Int64()) {
					t.Fatalf("incorrect sum for %d + %d * %d", s, a, b)
				}
				if !ok && exact.IsInt64() && product.IsInt64() {
					t.Fatalf("declined safe sum for %d + %d * %d", s, a, b)
				}
			}
		}
	}
}
