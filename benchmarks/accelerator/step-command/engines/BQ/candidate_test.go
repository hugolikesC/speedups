package engine

import (
	"math/big"
	"slices"
	"testing"
)

func checkedLiteral(start []int64, schedule [][][]int64, ticks int64) []big.Int {
	if ticks > 512 {
		panic("literal check too long")
	}
	d := len(start)
	x, y := make([]big.Int, d), make([]big.Int, d)
	for i, v := range start {
		x[i].SetInt64(v)
	}
	var factor, product big.Int
	for tick := int64(0); tick < ticks; tick++ {
		rows := schedule[tick%int64(len(schedule))]
		for i, row := range rows {
			y[i].SetInt64(row[d])
			for j, a := range row[:d] {
				if a != 0 {
					product.Mul(factor.SetInt64(a), &x[j])
					y[i].Add(&y[i], &product)
				}
			}
		}
		x, y = y, x
	}
	return x
}

func requireChecked(t *testing.T, start []int64, schedule [][][]int64, ticks int64, want []int64) {
	t.Helper()
	got, ok := Try(start, schedule, ticks)
	if !ok || !slices.Equal(got, want) {
		t.Fatalf("ticks %d got %v with success %v, want %v", ticks, got, ok, want)
	}
}

func TestCheckedSmallSchedules(t *testing.T) {
	seed := int64(313)
	draw := func(n int) int {
		seed = seed * 48271 % 2147483647
		return int(seed % int64(n))
	}
	for trial := 0; trial < 384; trial++ {
		d, p := trial%16+1, (trial/16)%16+1
		dense := trial >= 320
		if dense {
			d, p = 2+draw(3), 1+draw(4)
		}
		start := make([]int64, d)
		for i := range start {
			start[i] = int64(draw(2001) - 1000)
		}
		steps := make([][][]int64, p)
		for i := range steps {
			steps[i] = make([][]int64, d)
			for j := range steps[i] {
				row := make([]int64, d+1)
				if dense {
					for k := range row {
						row[k] = int64(draw(5) - 2)
					}
				} else {
					if draw(6) != 0 {
						row[draw(d)] = int64(2*draw(2) - 1)
					}
					row[d] = int64(draw(2001) - 1000)
				}
				steps[i][j] = row
			}
		}
		ticks := int64(draw(28)*p + draw(p))
		if dense {
			ticks = int64(1 + draw(10))
		}
		want := checkedLiteral(start, steps, ticks)
		got, ok := Try(start, steps, ticks)
		if !ok || len(got) != d {
			t.Fatalf("declined bounded trial %d at tick %d", trial, ticks)
		}
		for i, v := range got {
			if !want[i].IsInt64() || v != want[i].Int64() {
				t.Fatalf("trial %d slot %d got %d, want %s", trial, i, v, want[i].String())
			}
		}
	}
}

func TestCheckedSimultaneous(t *testing.T) {
	start := []int64{7, -4}
	steps := [][][]int64{
		{{0, 1, 2}, {1, 0, -1}},
		{{0, 0, 9}, {1, -1, 0}},
	}
	out, ok := Try(start, steps, 0)
	if !ok || !slices.Equal(out, start) {
		t.Fatal("zero ticks changed the values")
	}
	out[0] = 100
	if start[0] != 7 {
		t.Fatal("returned state aliases the input")
	}
	requireChecked(t, start, steps, 1, []int64{-2, 6})
	requireChecked(t, start, steps, 2, []int64{9, -8})
	requireChecked(t, start, steps, 3, []int64{-6, 8})
}

func TestCheckedLongDrift(t *testing.T) {
	const n int64 = 1_000_000_000_000_000
	// An initial reset precedes an alternating pair that gains one per two ticks.
	swap := [][][]int64{{{0, 0, 0, 0}, {0, 0, 1, 2}, {0, 1, 0, -1}}}
	requireChecked(t, []int64{12, 5, 6}, swap, n, []int64{0, 5 + n/2, 6 + n/2})
	// The unused field has unbounded matrix powers but stays identically zero.
	inactive := [][][]int64{{{1000000, 0, 0}, {0, 1, -3}}}
	requireChecked(t, []int64{0, 7}, inactive, n, []int64{0, 7 - 3*n})
	const m int64 = 2_000_000_000
	triangle := [][][]int64{{{1, 1, 0}, {0, 1, 1}}}
	requireChecked(t, []int64{0, -5}, triangle, m, []int64{m*(m-1)/2 - 5*m, m - 5})
}

func TestCheckedLongRotation(t *testing.T) {
	const d = 13
	const ticks int64 = 1_000_000_000_000_000
	start, want := make([]int64, d), make([]int64, d)
	steps := make([][][]int64, 3)
	for j := range steps {
		steps[j] = make([][]int64, d)
	}
	// Add the index, rotate, then cancel the rotated index and add three.
	for i := range start {
		start[i] = int64(i*i - 20)
		for _, step := range steps {
			step[i] = make([]int64, d+1)
		}
		steps[0][i][i], steps[0][i][d] = 1, int64(i)
		steps[1][i][(i+1)%d] = 1
		steps[2][i][i], steps[2][i][d] = 1, int64(3-(i+1)%d)
	}
	// One residual step follows the complete periods.
	q := ticks / 3
	for i := range want {
		want[i] = start[(i+int(q%d))%d] + 3*q + int64(i)
	}
	requireChecked(t, start, steps, ticks, want)
}

func TestCheckedLimits(t *testing.T) {
	double := [][][]int64{{{2, 0}}}
	requireChecked(t, []int64{1}, double, 62, []int64{1 << 62})
	requireChecked(t, []int64{-1}, double, 63, []int64{-1 << 63})
	requireChecked(t, []int64{0}, double, 1_000_000_000_000_000, []int64{0})
	for _, ticks := range []int64{63, 64, 1_000_000_000_000_000} {
		if out, ok := Try([]int64{1}, double, ticks); ok || out != nil {
			t.Fatalf("oversized power at tick %d returned %v", ticks, out)
		}
	}
	increment := [][][]int64{{{1, 1000000}}}
	if out, ok := Try([]int64{0}, increment, 1_000_000_000_000_000); ok || out != nil {
		t.Fatal("accepted a drift of 10^21")
	}
	// Each pair advances the first field by one million. Only the final
	// partial period exposes the scaled result of 10^19.
	prefix := [][][]int64{
		{{1000000, 0, 0}, {1, 0, 0}},
		{{0, 1, 1000000}, {0, 0, 0}},
	}
	if out, ok := Try([]int64{0, 0}, prefix, 20_000_001); ok || out != nil {
		t.Fatal("missed overflow in the residual step")
	}
}

func TestCheckedDenseBound(t *testing.T) {
	const d = 16
	first, second := make([][]int64, d), make([][]int64, d)
	start, want := make([]int64, d), make([]int64, d)
	start[0] = 1000000
	for i := range first {
		first[i] = make([]int64, d+1)
		first[i][0] = 500000
		second[i] = make([]int64, d+1)
		for j := range second[i] {
			second[i][j] = 1000000
		}
		want[i] = 8_000_000_000_001_000_000
	}
	steps := [][][]int64{first, second}
	requireChecked(t, start, steps, 2, want)
	for i := range first {
		first[i][0] = 600000
	}
	if out, ok := Try(start, steps, 2); ok || out != nil {
		t.Fatal("missed overflow adding sixteen individually valid products")
	}
}

func TestCheckedProducts(t *testing.T) {
	values := []int64{-1 << 63, -1<<63 + 1, -1<<31 - 1, -1 << 31, -2, -1, 0,
		1, 2, 1 << 31, 1<<31 + 1, 1<<63 - 2, 1<<63 - 1}
	var aBig, bBig, sBig, product, sum big.Int
	for _, a := range values {
		for _, b := range values {
			product.Mul(aBig.SetInt64(a), bBig.SetInt64(b))
			for _, s := range values {
				sum.Add(&product, sBig.SetInt64(s))
				got, ok := addProduct64(s, a, b)
				if ok && (!sum.IsInt64() || got != sum.Int64()) ||
					!ok && product.IsInt64() && sum.IsInt64() {
					t.Fatalf("sum %d + %d * %d got %d and %v, exact %s", s, a, b, got, ok, sum.String())
				}
			}
		}
	}
}
