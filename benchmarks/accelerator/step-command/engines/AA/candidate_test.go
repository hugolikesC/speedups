package engine

import (
	"math/big"
	"testing"
)

// literalForTest constructs fresh values for every row of every short step.
func literalForTest(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	d := len(state)
	values := make([]*big.Int, d)
	for i, x := range state {
		values[i] = big.NewInt(x)
	}
	for t := int64(0); t < ticks; t++ {
		after := make([]*big.Int, d)
		for i, row := range schedule[t%int64(len(schedule))] {
			value := big.NewInt(row[d])
			for j, coeff := range row[:d] {
				if coeff != 0 {
					term := new(big.Int).Mul(big.NewInt(coeff), values[j])
					value = new(big.Int).Add(value, term)
				}
			}
			after[i] = value
		}
		values = after
	}
	return values
}

func checkAdvance(t *testing.T, state []int64, schedule [][][]int64, ticks int64, want []*big.Int) {
	t.Helper()
	got, ok := Advance(state, schedule, ticks)
	if !ok || len(got) != len(want) {
		t.Fatalf("unexpected decline or length at %d ticks with %d fields", ticks, len(state))
	}
	for i := range want {
		if got[i] == nil || got[i].Cmp(want[i]) != 0 {
			t.Fatalf("ticks %d field %d got %v want %v", ticks, i, got[i], want[i])
		}
	}
}

func TestSmallSchedules(t *testing.T) {
	seed := int64(23249)
	draw := func(n int64) int64 {
		seed = (48271 * seed) % 2147483647
		return seed % n
	}
	for trial := 0; trial < 320; trial++ {
		d := 1 + int(draw(6))
		state := make([]int64, d)
		for i := range state {
			state[i] = draw(81) - 40
		}
		schedule := make([][][]int64, 1+int(draw(7)))
		for s := range schedule {
			schedule[s] = make([][]int64, d)
			for i := range schedule[s] {
				row := make([]int64, d+1)
				for j := range row {
					if draw(4) != 0 {
						row[j] = draw(7) - 3
					}
				}
				schedule[s][i] = row
			}
		}
		ticks := int64(trial % 69)
		want := literalForTest(state, schedule, ticks)
		checkAdvance(t, state, schedule, ticks, want)
	}
}

func TestResetAndSimultaneousSwap(t *testing.T) {
	initial := []int64{9, -5, 4}
	schedule := [][][]int64{
		{{0, 1, 0, 0}, {1, 0, 0, 0}, {1, -1, 0, 1}},
		{{0, 0, 0, -7}, {0, 0, 0, 0}, {0, 1, -1, -2}},
		{{0, 0, 1, 2}, {0, 0, 0, 0}, {0, 0, 0, 0}},
	}
	for _, ticks := range []int64{0, 1, 2, 3, 31, 32, 33, 34, 35, 79} {
		checkAdvance(t, initial, schedule, ticks, literalForTest(initial, schedule, ticks))
	}
}

func TestAllColumnsAndLargeShortProducts(t *testing.T) {
	state := make([]int64, 16)
	schedule := make([][][]int64, 16)
	for s := range schedule {
		state[s] = 1000000
		schedule[s] = make([][]int64, 16)
		for i := range schedule[s] {
			row := make([]int64, 17)
			if s == 0 {
				for j := range row {
					row[j] = 1000000
				}
			} else {
				row[(i+1)%16] = -1
				row[16] = int64(i - s)
			}
			schedule[s][i] = row
		}
	}
	for _, ticks := range []int64{1, 2, 15, 16, 17, 48, 55, 65} {
		checkAdvance(t, state, schedule, ticks, literalForTest(state, schedule, ticks))
	}
}

func TestMachineBoundAndRestart(t *testing.T) {
	// The first step reaches the exact permitted magnitude for a
	// following step. The signed dense sum fits, but its successor
	// needs more than 64 bits and must restart on the exact path.
	state := make([]int64, 16)
	first, second := make([][]int64, 16), make([][]int64, 16)
	for i := range state {
		state[i] = 500000
		first[i], second[i] = make([]int64, 17), make([]int64, 17)
		first[i][i] = -1000000
		for j := range second[i] {
			second[i][j] = 1000000
		}
		second[i][16] = -1000000
	}
	schedule := [][][]int64{first, second}
	for _, ticks := range []int64{2, 3, 4} {
		checkAdvance(t, state, schedule, ticks, literalForTest(state, schedule, ticks))
	}
}

func TestLongPartialPeriods(t *testing.T) {
	// A complete period maps (x,y) to (x+3, y+x-3).
	state := []int64{3, -5}
	schedule := [][][]int64{
		{{0, 1, 0}, {1, 0, 0}},
		{{0, 1, 4}, {1, 1, 0}},
		{{1, 0, -1}, {0, 1, -3}},
	}
	for _, ticks := range []int64{1000000000000000, 999999999999999, 999999999999998} {
		p := ticks / 3
		x := big.NewInt(3 + 3*p)
		twicePairs := new(big.Int).Mul(big.NewInt(p), big.NewInt(p-1))
		pairs := new(big.Int).Quo(twicePairs, big.NewInt(2))
		increase := new(big.Int).Mul(pairs, big.NewInt(3))
		y := new(big.Int).Sub(increase, big.NewInt(5))
		switch ticks % 3 {
		case 1:
			x, y = y, x
		case 2:
			x, y = new(big.Int).Add(x, big.NewInt(4)), new(big.Int).Add(y, x)
		}
		checkAdvance(t, state, schedule, ticks, []*big.Int{x, y})
	}
}

func TestLimitAndOversize(t *testing.T) {
	schedule := [][][]int64{{{2, 0}}}
	edge := new(big.Int).Lsh(big.NewInt(1), 4095)
	checkAdvance(t, []int64{1}, schedule, 4095, []*big.Int{edge})
	for _, pair := range [][2]int64{{0, 4096}, {1, 4096}, {2, 4095}, {1, 1000000000000000}} {
		got, ok := Advance([]int64{pair[0]}, schedule, pair[1])
		if ok || got != nil {
			t.Fatalf("oversized transformation or result accepted after %d ticks", pair[1])
		}
	}
}

func TestCancellationAcrossTheLimit(t *testing.T) {
	// B*A = 2I. A leaves equal coordinates unchanged, even when its
	// individual products are wider than 4096 bits on the final step.
	schedule := [][][]int64{
		{{200001, -200000, 0}, {200000, -199999, 0}},
		{{-399998, 400000, 0}, {-400000, 400002, 0}},
	}
	edge := new(big.Int).Lsh(big.NewInt(1), 4095)
	checkAdvance(t, []int64{1, 1}, schedule, 8191, []*big.Int{edge, edge})
}

func TestSeparateOutputs(t *testing.T) {
	state := []int64{5, 8}
	schedule := [][][]int64{{{0, 0, 7}, {0, 0, 7}}}
	got, ok := Advance(state, schedule, 1000000000000000)
	if !ok || len(got) != 2 || got[0] == nil || got[1] == nil {
		t.Fatal("missing reset result")
	}
	got[0].SetInt64(-30)
	if got[1].Cmp(big.NewInt(7)) != 0 || state[0] != 5 || state[1] != 8 || schedule[0][0][2] != 7 {
		t.Fatal("values were shared or the inputs changed")
	}
	checkAdvance(t, state, schedule, 34, []*big.Int{big.NewInt(7), big.NewInt(7)})
}
