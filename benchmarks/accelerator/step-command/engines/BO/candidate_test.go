package engine

import (
	"math/big"
	"slices"
	"testing"
)

// Only small counts reach this oracle. Every operation uses arbitrary
// precision and separate input and output vectors for simultaneous updates.
func literalReference(initial []int64, schedule [][][]int64, ticks int64) []big.Int {
	if ticks > 300 {
		panic("literal test count too large")
	}
	n := len(initial)
	x, y := make([]big.Int, n), make([]big.Int, n)
	for i, v := range initial {
		x[i].SetInt64(v)
	}
	var factor, term big.Int
	for t := int64(0); t < ticks; t++ {
		for i, row := range schedule[t%int64(len(schedule))] {
			y[i].SetInt64(row[n])
			for j, c := range row[:n] {
				factor.SetInt64(c)
				term.Mul(&factor, &x[j])
				y[i].Add(&y[i], &term)
			}
		}
		x, y = y, x
	}
	return x
}

func requireAnswer(t *testing.T, x []int64, schedule [][][]int64, ticks int64, want []int64) {
	t.Helper()
	got, ok := Try(x, schedule, ticks)
	if !ok || !slices.Equal(got, want) {
		t.Fatalf("ticks %d, input %v, steps %v, got %v and %v, want %v", ticks, x, schedule, got, ok, want)
	}
}

func requireDecline(t *testing.T, x []int64, schedule [][][]int64, ticks int64) {
	t.Helper()
	got, ok := Try(x, schedule, ticks)
	if ok || got != nil {
		t.Fatalf("ticks %d, expected decline, got %v and %v", ticks, got, ok)
	}
}

func checkLiteral(t *testing.T, x []int64, schedule [][][]int64, ticks int64) {
	t.Helper()
	ref := literalReference(x, schedule, ticks)
	want := make([]int64, len(x))
	for i := range ref {
		if !ref[i].IsInt64() {
			t.Fatal("test generator exceeded its bound")
		}
		want[i] = ref[i].Int64()
	}
	requireAnswer(t, x, schedule, ticks, want)
}

func TestSmallSchedules(t *testing.T) {
	seed := int64(54317)
	draw := func(n int) int {
		seed = (48271 * seed) % 2147483647
		return int(seed % int64(n))
	}
	for trial := 0; trial < 360; trial++ {
		d, p := 1+draw(5), 1+draw(6)
		ticks := int64(draw(16))
		switch trial % 3 {
		case 1:
			ticks = int64(17 + draw(60))
		case 2:
			d = 2 + draw(4)
			ticks = int64(65 + draw(33))
		}
		x := make([]int64, d)
		for j := range x {
			x[j] = int64(draw(19) - 9)
		}
		schedule := make([][][]int64, p)
		for k := range schedule {
			step := make([][]int64, d)
			for i := range step {
				row := make([]int64, d+1)
				row[d] = int64(draw(11) - 5)
				switch trial % 3 {
				case 0:
					// At most 15 steps with row norm at most ten.
					for j := range d {
						row[j] = int64(draw(5) - 2)
					}
				case 1:
					// Copies, sign changes, shared sources and resets.
					if draw(5) != 0 {
						row[draw(d)] = int64(2*draw(2) - 1)
					}
				case 2:
					// A triangular accumulation with polynomial growth.
					row[i] = 1
					if i > 0 {
						row[i-1] = int64(2*draw(2) - 1)
					}
				}
				step[i] = row
			}
			schedule[k] = step
		}
		checkLiteral(t, x, schedule, ticks)
	}
}

func TestSimultaneousAndIndependent(t *testing.T) {
	x := []int64{3, -7, 4}
	s := [][][]int64{
		{{0, 1, 0, 2}, {1, 0, 0, -1}, {0, 0, 0, 9}},
		{{0, 0, -1, 2}, {0, 1, 0, 3}, {1, 0, 0, 4}},
	}
	zero, ok := Try(x, s, 0)
	if !ok || !slices.Equal(zero, x) {
		t.Fatal("zero ticks changed values")
	}
	zero[0] = 77
	requireAnswer(t, x, s, 1, []int64{-5, 2, 9})
	first, ok := Try(x, s, 2)
	if !ok || !slices.Equal(first, []int64{-7, 5, -1}) {
		t.Fatal("incorrect two-step order")
	}
	for _, ticks := range []int64{3, 9, 10, 11, 35, 51, 99} {
		checkLiteral(t, x, s, ticks)
	}
	if !slices.Equal(x, []int64{3, -7, 4}) || !slices.Equal(first, []int64{-7, 5, -1}) {
		t.Fatal("input or previous reply changed")
	}
	if !slices.Equal(s[0][0], []int64{0, 1, 0, 2}) || !slices.Equal(s[1][2], []int64{1, 0, 0, 4}) {
		t.Fatal("schedule changed")
	}
}

func TestMaximumDimensions(t *testing.T) {
	x := make([]int64, 16)
	s := make([][][]int64, 16)
	for k := range s {
		x[k] = int64(k - 8)
		s[k] = make([][]int64, 16)
		for i := range x {
			row := make([]int64, 17)
			row[(i+1)%16] = 1
			row[16] = int64(k - i)
			s[k][i] = row
		}
	}
	checkLiteral(t, x, s, 47)
	// Couple two rows so each full period doubles their sum. This also
	// rules out a constant displacement and exercises full-width powers.
	s[0][0][2] = 1
	s[0][1][1] = 1
	checkLiteral(t, x, s, 275)
}

func TestLongLinks(t *testing.T) {
	const ticks int64 = 1_000_000_000_000_000
	q := ticks / 3
	// A whole schedule shifts x, y and z by 2, -1 and -8.
	// The fourth field after the period is the entering y minus four.
	x := []int64{4, -8, 11, 90}
	s := [][][]int64{
		{{0, 1, 0, 0, 3}, {1, 0, 0, 0, -4}, {0, 0, -1, 0, 7}, {0, 0, 0, 0, 13}},
		{{1, 0, 0, 0, 2}, {0, 1, 0, 0, 1}, {0, 0, 1, 0, 3}, {0, 0, 1, 0, 0}},
		{{0, 1, 0, 0, 5}, {1, 0, 0, 0, -6}, {0, 0, -1, 0, 2}, {1, 0, 0, 0, -9}},
	}
	requireAnswer(t, x, s, ticks-1, []int64{4 + 2*q, -8 - q, 11 - 8*q, -11 - q})
	requireAnswer(t, x, s, ticks, []int64{-5 - q, 2 * q, 8*q - 4, 13})

	// The first two coordinates have period four. The others follow
	// their history with one and two steps of delay or reset outright.
	flips := [][][]int64{{
		{0, -1, 0, 0, 0, 10}, {1, 0, 0, 0, 0, 3},
		{0, 1, 0, 0, 0, 5}, {0, 0, -1, 0, 0, -2}, {0, 0, 0, 0, 0, 42},
	}}
	requireAnswer(t, []int64{4, -8, 111, 102, 0}, flips, ticks, []int64{4, -8, 11, -28, 42})

	// Each three-link turn adds six to every coordinate.
	rotate := [][][]int64{{{0, 1, 0, 3}, {0, 0, 1, -5}, {1, 0, 0, 8}}}
	requireAnswer(t, []int64{4, -8, 11}, rotate, ticks, []int64{6*q - 5, 6*q + 6, 6*q + 12})
}

func TestLongMixed(t *testing.T) {
	const ticks int64 = 1_000_000_000_000_000
	// A fixed input in a map whose coefficients grow rapidly.
	fixed := [][][]int64{{{1000000, -999999, 0}, {-999999, 1000000, 0}}}
	requireAnswer(t, []int64{-5, -5}, fixed, ticks, []int64{-5, -5})

	// A three-stop counter receives 2, -3 and 5 plus two per tick.
	counter := [][][]int64{{
		{0, 1, 0, 0, 0}, {0, 0, 1, 0, 0}, {1, 0, 0, 0, 0}, {1, 0, 0, 1, 2},
	}}
	requireAnswer(t, []int64{2, -3, 5, 7}, counter, ticks, []int64{-3, 5, 2, 11 + 10*(ticks/3)})

	// Each period adds the first and third readings, rotating once
	// between additions. Five periods add twice the sum of the readings.
	var s [][][]int64
	for k := 0; k < 3; k++ {
		step := make([][]int64, 6)
		for i := range step {
			step[i] = make([]int64, 7)
			if i < 5 && k == 1 {
				step[i][(i+1)%5] = 1
			} else {
				step[i][i] = 1
			}
		}
		if k == 0 {
			step[5][0] = 1
		} else if k == 2 {
			step[5][1] = 1
		}
		s = append(s, step)
	}
	// Three additional periods add 4, 6 and 8. The residual step adds 4.
	requireAnswer(t, []int64{1, 2, 3, 4, 5, -3}, s, ticks, []int64{4, 5, 1, 2, 3, 19 + 30*(ticks/15)})
}

func TestCheckedLimits(t *testing.T) {
	const turns int64 = 922337203685478
	const high int64 = 1<<63 - 1
	const low int64 = -1 << 63
	up, down := [][][]int64{{{1, 10000}}}, [][][]int64{{{1, -10000}}}
	requireAnswer(t, []int64{-4193}, up, turns, []int64{high})
	requireAnswer(t, []int64{4192}, down, turns, []int64{low})
	requireDecline(t, []int64{-4192}, up, turns)
	requireDecline(t, []int64{4191}, down, turns)
	double := [][][]int64{{{2, 0}}}
	requireAnswer(t, []int64{-1}, double, 63, []int64{low})
	requireAnswer(t, []int64{0}, [][][]int64{{{2, 1}}}, 63, []int64{high})
	large := literalReference([]int64{1}, double, 63)
	if large[0].IsInt64() || large[0].Cmp(new(big.Int).Lsh(big.NewInt(1), 63)) != 0 {
		t.Fatal("bad boundary reference")
	}
	requireDecline(t, []int64{1}, double, 63)
	requireDecline(t, []int64{1}, double, 1_000_000_000_000_000)
}

func TestBoundedTrajectory(t *testing.T) {
	// The five active coordinates rotate. The last remains zero even
	// though its coefficient in the fourth power exceeds the word size.
	s := [][][]int64{{
		{0, 1, 0, 0, 0, 0, 0}, {0, 0, 1, 0, 0, 0, 0},
		{0, 0, 0, 1, 0, 0, 0}, {0, 0, 0, 0, 1, 0, 0},
		{1, 0, 0, 0, 0, 0, 0}, {0, 0, 0, 0, 0, 1000000, 0},
	}}
	checkLiteral(t, []int64{1, 2, 3, 4, 5, 0}, s, 101)
}

func TestCompositeEntryBound(t *testing.T) {
	const limit int64 = 1 << 29
	var m affineBlock
	for i := range m {
		for j := range m[i] {
			m[i][j] = limit
		}
	}
	var row [17]int64
	if !m.small(16) || !composeRow(row[:], m[0][:], &m, 16, m.small(16)) {
		t.Fatal("full-width bounded multiplication declined")
	}
	for _, c := range row[:16] {
		if c != 1<<62 {
			t.Fatal("wrong product at the small-entry limit")
		}
	}
	if row[16] != (1<<62)+limit {
		t.Fatal("wrong offset at the small-entry limit")
	}
	m[15][16] = -limit - 1
	if m.small(16) {
		t.Fatal("oversized negative offset accepted by the unchecked loop")
	}
}

func TestSignedProducts(t *testing.T) {
	values := []int64{-1 << 63, -1<<63 + 1, -3037000500, -3037000499, -1 << 30, -2, -1, 0, 1, 2, 1 << 30, 3037000499, 3037000500, 1<<63 - 2, 1<<63 - 1}
	for _, a := range values {
		for _, b := range values {
			p := new(big.Int).Mul(big.NewInt(a), big.NewInt(b))
			for _, c := range values {
				want := new(big.Int).Add(p, big.NewInt(c))
				got, ok := addProduct(c, a, b)
				if (ok && (!want.IsInt64() || want.Int64() != got)) || (!ok && p.IsInt64() && want.IsInt64()) {
					t.Fatalf("unsafe or missing result for %d + %d * %d", c, a, b)
				}
			}
		}
	}
}
