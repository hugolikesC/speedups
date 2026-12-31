package expert

import (
	"math/big"
	"slices"
	"testing"
)

// Each layout pair specifies a repeating width and a setup count. These
// fixtures use complete three-phase labels. Tiny combined phases are separate.
func printers(layout ...[2]int) ([]int, []int64) {
	var next []int
	var cost []int64
	lengths := [4]int64{152, 76, 203, 102}
	setup := [4]int64{18, 70, 33, 0}
	for id, shape := range layout {
		base := len(next)
		width := shape[0]
		overhang := int64(6 + id%11)
		for i := range width {
			next = append(next, base+(i+1)%width)
			phaseCost := [3]int64{lengths[(i/3+id)%4], overhang, -overhang}
			cost = append(cost, phaseCost[i%3])
		}
		for j := range shape[1] {
			target := base + width
			if j == 0 {
				target = base
			}
			next = append(next, target)
			cost = append(cost, setup[j])
		}
	}
	return next, cost
}

func checkShort(t *testing.T, next []int, cost []int64, qs [][2]int64) {
	t.Helper()
	ns, cs, requests := slices.Clone(next), slices.Clone(cost), slices.Clone(qs)
	states, totals := Solve(next, cost, qs)
	if !slices.Equal(next, ns) || !slices.Equal(cost, cs) || !slices.Equal(qs, requests) {
		t.Fatal("changed an input")
	}
	if len(states) != len(qs) || len(totals) != len(qs) {
		t.Fatal("wrong answer lengths")
	}
	for i, q := range qs {
		if q[1] > 150 {
			t.Fatal("literal check is limited to short requests")
		}
		x := int(q[0])
		var want int64
		for s := int64(0); s < q[1]; s++ {
			want += cost[x]
			x = next[x]
		}
		if states[i] != x || totals[i] == nil || !totals[i].IsInt64() || totals[i].Int64() != want {
			t.Fatalf("query %v got (%d,%v), want (%d,%d)", q, states[i], totals[i], x, want)
		}
	}
}

func exercise(t *testing.T, next []int, cost []int64) {
	t.Helper()
	checkShort(t, next, cost, nil)
	var batch [][2]int64
	for x := len(next) - 1; x >= 0; x-- {
		start := int64(x)
		checkShort(t, next, cost, [][2]int64{{start, 139}, {start, 2}})
		for _, k := range []int64{0, 1, 2, 3, 4, 5, 6, 7, 9, 15, 56, 57, 65, 66, 67, 68, 69, 132, 133, 134, 139} {
			batch = append(batch, [2]int64{start, k})
		}
	}
	checkShort(t, next, cost, batch)
}

func TestPrinterShapes(t *testing.T) {
	exercise(t, []int{0}, []int64{203})
	exercise(t, []int{1, 0}, []int64{219, -16})
	for setup := 0; setup <= 4; setup++ {
		next, cost := printers([2]int{3, setup})
		exercise(t, next, cost)
	}
	next, cost := printers([2]int{9, 3}, [2]int{12, 2}, [2]int{9, 4}, [2]int{57, 3}, [2]int{66, 2})
	exercise(t, next, cost)
}

func TestPartialTurns(t *testing.T) {
	const count int64 = 1_000_000_000_000_000
	// The six departures sum to 279. The requested count has remainder
	// four, or three after alignment and two after any other setup.
	const full = (count / 6) * 279
	next := []int{1, 2, 3, 4, 5, 0, 0, 6, 6, 6}
	cost := []int64{76, 10, -10, 203, 10, -10, 7, 110, 34, 0}
	qs := [][2]int64{
		{7, count}, {5, 1}, {0, count}, {2, count}, {7, count},
		{6, count}, {9, count}, {5, 1}, {0, 0}, {0, 0},
		{8, count}, {4, count}, {5, count}, {4, count - 4}, {7, 1},
	}
	wantStates := []int{2, 0, 4, 0, 2, 3, 2, 0, 0, 0, 2, 2, 3, 4, 6}
	wantTotals := []int64{
		full + 203, -10, full + 279, full + 193, full + 203,
		full + 83, full + 93, -10, 0, 0,
		full + 127, full + 86, full + 66, full, 110,
	}
	states, totals := Solve(next, cost, qs)
	if !slices.Equal(states, wantStates) || len(totals) != len(qs) {
		t.Fatalf("incorrect phase order %v", states)
	}
	for i, want := range wantTotals {
		if totals[i] == nil || totals[i].Cmp(big.NewInt(want)) != 0 {
			t.Fatalf("query %v got %v, want %d", qs[i], totals[i], want)
		}
	}
	// Mutations must not affect duplicates or a different call.
	_, again := Solve(next, cost, qs[:1])
	for _, pair := range [][2]int{{0, 4}, {1, 7}, {8, 9}} {
		a, b := totals[pair[0]], totals[pair[1]]
		a.SetInt64(123)
		if a == b || b.Cmp(big.NewInt(wantTotals[pair[1]])) != 0 {
			t.Fatal("duplicate answers share storage")
		}
	}
	if len(again) != 1 || again[0] == nil || again[0].Cmp(big.NewInt(full+203)) != 0 {
		t.Fatal("sparse reply changed")
	}
}

func TestWideSignedTotals(t *testing.T) {
	// Use the same graph with larger legal costs to cross both signed
	// limits. Starting from phase seven spends -35 and then 17 in setup.
	const count int64 = 1_000_000_000_000_000
	next := []int{1, 2, 3, 4, 5, 0, 0, 6, 6, 6}
	qs := [][2]int64{{2, count}, {7, count - 1}, {5, count - 2}, {2, count}, {6, count}}
	for _, rate := range []int64{-1000000, 1000000, -9224, 9223, 0} {
		cost := []int64{rate, rate, rate, rate, rate, rate, 17, -35, 8, 0}
		for _, group := range [][][2]int64{qs, qs[:2]} {
			states, totals := Solve(next, cost, group)
			if len(states) != len(group) || len(totals) != len(group) {
				t.Fatal("incomplete wide answers")
			}
			for i, q := range group {
				start, elapsed := q[0], q[1]
				var setup int64
				switch start {
				case 7:
					start, elapsed, setup = 0, elapsed-2, -18
				case 6:
					start, elapsed, setup = 0, elapsed-1, 17
				}
				want := new(big.Int).Mul(big.NewInt(elapsed), big.NewInt(rate))
				want.Add(want, big.NewInt(setup))
				if states[i] != int((start+elapsed)%6) || totals[i] == nil || totals[i].Cmp(want) != 0 {
					t.Fatalf("rate %d query %v got (%d,%v), want total %v", rate, q, states[i], totals[i], want)
				}
			}
			if len(group) == len(qs) {
				saved := new(big.Int).Set(totals[3])
				totals[0].SetInt64(900)
				if totals[3].Cmp(saved) != 0 {
					t.Fatal("shared wide result")
				}
			}
		}
	}
}

func TestOnePhaseBounds(t *testing.T) {
	const count int64 = 1_000_000_000_000_000
	qs := [][2]int64{{0, count}, {0, 0}, {0, 1}, {0, count - 1}}
	for _, rate := range []int64{-1000000, -9224, -9223, 203, 9223, 9224, 1000000} {
		states, totals := Solve([]int{0}, []int64{rate}, qs)
		if len(states) != len(qs) || len(totals) != len(qs) {
			t.Fatal("missing single-phase replies")
		}
		for i, q := range qs {
			want := new(big.Int).Mul(big.NewInt(rate), big.NewInt(q[1]))
			if states[i] != 0 || totals[i] == nil || totals[i].Cmp(want) != 0 {
				t.Fatalf("rate %d count %d got %v, want %v", rate, q[1], totals[i], want)
			}
		}
	}
}

func TestSparseCatalogue(t *testing.T) {
	next, cost := printers([2]int{57, 3}, [2]int{57, 3}, [2]int{57, 3}, [2]int{66, 2})
	checkShort(t, next, cost, [][2]int64{{247, 135}, {117, 61}, {56, 114}})
	// The final component has the maximum width and two setup actions.
	// For a constant signed movement, every departure costs exactly one rate.
	const count int64 = 1_000_000_000_000_000
	for _, rate := range []int64{-1000000, 1000000} {
		for i := range cost {
			cost[i] = rate
		}
		qs := [][2]int64{{247, count}, {245, count - 1}, {246, count - 2}, {180, count - 3}}
		states, totals := Solve(next, cost, qs)
		if len(states) != len(qs) || len(totals) != len(qs) {
			t.Fatal("missing maximum-width replies")
		}
		offsets := []int64{-2, 65, -1, 0}
		for i, q := range qs {
			want := new(big.Int).Mul(big.NewInt(rate), big.NewInt(q[1]))
			if states[i] != 180+int((q[1]+offsets[i])%66) || totals[i] == nil || totals[i].Cmp(want) != 0 {
				t.Fatalf("maximum width query %v got (%d,%v), want movement %v", q, states[i], totals[i], want)
			}
		}
	}
}
