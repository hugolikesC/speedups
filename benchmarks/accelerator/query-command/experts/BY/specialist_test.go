package expert

import (
	"math/big"
	"testing"
)

// This oracle uses the original ordered pairs and exact arithmetic throughout.
func pairSum(left, right []Row) *big.Int {
	var answer, a, b, gap big.Int
	for _, first := range left {
		a.SetInt64(first[2])
		for _, second := range right {
			if first[1] == second[1] {
				b.SetInt64(second[2])
				gap.Sub(&a, &b)
				gap.Mul(&gap, &gap)
				answer.Add(&answer, &gap)
			}
		}
	}
	return &answer
}

func checkPairs(t *testing.T, left, right []Row) {
	t.Helper()
	a, b := append([]Row(nil), left...), append([]Row(nil), right...)
	want := pairSum(a, b)
	got := Solve(left, right)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("got %v, want %v for %v and %v", got, want, a, b)
	}
	for i := range a {
		if left[i] != a[i] {
			t.Fatal("changed a row in the first table")
		}
	}
	for i := range b {
		if right[i] != b[i] {
			t.Fatal("changed a row in the second table")
		}
	}
}

func TestSmallPairs(t *testing.T) {
	state := int64(39079)
	draw := func(n int64) int64 {
		state = state * 48271 % 2147483647
		return state % n
	}
	sizes := [...]int64{-1000000, 1000000, -1, 0, 1, -8192, 777}
	keys := [...]int64{-1000000, 1000000, -19, 0, 7, 23}
	rows := func(n int) []Row {
		r := make([]Row, n)
		for i := range r {
			r[i] = Row{draw(9) - 4, draw(5) - 2, sizes[draw(int64(len(sizes)))], draw(2000001) - 1000000}
			if i > 0 && draw(4) == 0 {
				r[i] = r[i-1]
			}
		}
		return r
	}
	for trial := 0; trial < 384; trial++ {
		l, r := rows(3+int(draw(10))), rows(3+int(draw(10)))
		switch trial % 12 {
		case 0:
			l = nil
		case 1:
			for i := range l {
				l[i][1] = -1000000
			}
			for i := range r {
				r[i][1] = -1000000
			}
		case 2:
			for i := range l {
				l[i][1] = int64(i) - 6
			}
			for i := range r {
				r[i][1] = int64(len(r)-i) - 7
			}
		case 3:
			r = l
		case 4:
			r = append([]Row(nil), l...)
			for i := range r {
				r[i][0], r[i][3] = -1000000, 1000000
			}
		case 5:
			r = append([]Row(nil), l...)
			last := len(r) - 1
			if r[last][2] == 1000000 {
				r[last][2]--
			} else {
				r[last][2]++
			}
		case 6:
			for i := range l {
				l[i][1] = keys[draw(int64(len(keys)))]
			}
			for i := range r {
				r[i][1] = keys[draw(int64(len(keys)))]
			}
			l[0][1], l[1][1] = -1000000, 1000000
			r[0][1], r[1][1] = 1000000, -1000000
		case 7:
			l[0][1], l[1][1] = -1000000, 1000000
			l[2] = l[0]
			r = append([]Row(nil), l...)
		case 8:
			l = l[:1]
			r[0][1] = l[0][1]
		case 9:
			r = append([]Row(nil), l...)
			r[len(r)-1][1] = 1000000
		case 10:
			for i := range r {
				r[i][1] += 500
			}
		case 11:
			l[0], l[1] = Row{8, -2, -1000000, 8}, Row{8, -2, -1000000, 8}
			r = append(r, Row{8, -2, 1000000, 8})
		}
		checkPairs(t, l, r)
		checkPairs(t, r, l)
	}
}

func TestOverlappingSlicesAndFreshZeros(t *testing.T) {
	links := []Row{{9, -200, 2}, {7, 0, 3}, {9, -200, -5}, {3, 0, -3}, {7, -200, 0}}
	checkPairs(t, links[:4], links[1:])
	checkPairs(t, links[:1], links[:1])
	checkPairs(t, nil, nil)
	a, b := Solve(nil, nil), Solve(nil, nil)
	if a == nil || b == nil {
		t.Fatal("nil empty answer")
	}
	a.SetInt64(1)
	if b.Sign() != 0 {
		t.Fatal("empty answers share state")
	}
}

func TestLargeProducts(t *testing.T) {
	// Every cross pair has a gap of two million. The first two products
	// straddle the signed word limit, and the third exceeds 2^64.
	left, right := make([]Row, 4096), make([]Row, 3072)
	for i := range left {
		left[i] = Row{-20, -41, -1000000, 7}
	}
	for i := range right {
		right[i] = Row{-20, -41, 1000000, 7}
	}
	check := func(a, b []Row, pairs int64) {
		t.Helper()
		want := new(big.Int).Mul(big.NewInt(pairs), big.NewInt(4000000000000))
		if got := Solve(a, b); got == nil || got.Cmp(want) != 0 {
			t.Fatalf("got %v, want %v for %d nonzero pairs", got, want, pairs)
		}
	}
	check(left[:1536], right[:1501], 1536*1501)
	check(left[:1536], right[:1502], 1536*1502)
	check(left, right, 4096*3072)
	// Only pairs across the two equal-sized classes contribute, in both orders.
	for i := 0; i < len(left); i += 2 {
		left[i][2] = 1000000
	}
	check(left, append([]Row(nil), left...), 2*2048*2048)
}

func TestOneUnitAcrossSignedLimit(t *testing.T) {
	// Each of 2^11 rows at target 0 contributes 4095*2^40 plus
	// 3*(1 + 4 + ... + 4^19). The subtotal is 2^63 - 2^11.
	const half int64 = 1 << 19
	left, right := make([]Row, 2049), make([]Row, 4095)
	for i := 0; i < 2048; i++ {
		left[i][2] = -half
	}
	for i := range right {
		right[i][2] = half
	}
	for i := 0; i < 20; i++ {
		link := Row{0, 0, -half + (1 << i)}
		right = append(right, link, link, link)
	}
	// The last target adds 45^2 + 4^2 + 2^2 + 1 + 1 = 2047.
	left[2048][1] = 1
	for _, x := range []int64{45, 4, 2, 1, 1} {
		right = append(right, Row{0, 1, x})
	}
	want := big.NewInt(1<<63 - 1)
	for i := 0; i < 3; i++ {
		if i > 0 {
			right = append(right, Row{0, 1, 1})
			want.Add(want, big.NewInt(1))
		}
		if got := Solve(left, right); got == nil || got.Cmp(want) != 0 {
			t.Fatalf("got %v at the boundary, want %v", got, want)
		}
	}
}
