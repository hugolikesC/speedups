package expert

import (
	"math/big"
	"slices"
	"testing"
)

type shuttle struct {
	dx, dy, pickup, dropoff, clearance int64
	frame, payload, measured, prior    int64
}

func magnitude(n int64) int64 {
	if n < 0 {
		return -n
	}
	return n
}

// Reconstruct the input shape with explicit physical parameters.
func (s shuttle) inputs() ([]int64, [][][]int64) {
	x, y := int64(200), int64(160)
	if s.dx < 0 {
		x -= s.dx
	}
	if s.dy < 0 {
		y -= s.dy
	}
	rise := s.clearance - s.pickup
	drop := s.clearance - s.dropoff
	priorMass := s.prior * (s.payload + 2*s.frame)
	state := []int64{x, y, s.pickup, s.frame + s.measured,
		priorMass * magnitude(s.dx), priorMass * magnitude(s.dy),
		priorMass * (rise + drop), s.prior * s.payload}

	axes := [...]int{2, 0, 1, 2, 2, 0, 1, 2}
	distances := [...]int64{rise, s.dx, s.dy, -drop, drop, -s.dx, -s.dy, -rise}
	steps := make([][][]int64, 8)
	for leg, axis := range axes {
		step := make([][]int64, 8)
		for i := range step {
			step[i] = make([]int64, 9)
			step[i][i] = 1
		}
		step[axis][8] = distances[leg]
		step[axis+4][3] = magnitude(distances[leg])
		if leg == 3 {
			step[3][3], step[3][8] = 0, s.frame
			step[7][3], step[7][8] = 1, -s.frame
		} else if leg == 7 {
			step[3][3], step[3][8] = 0, s.frame+s.payload
		}
		steps[leg] = step
	}
	return state, steps
}

func literalCrane(state []int64, steps [][][]int64, ticks int64) []*big.Int {
	values := make([]*big.Int, len(state))
	for i, v := range state {
		values[i] = big.NewInt(v)
	}
	for n := int64(0); n < ticks; n++ {
		next := make([]*big.Int, len(state))
		for i, row := range steps[n%int64(len(steps))] {
			sum := big.NewInt(row[len(state)])
			for j, prev := range values {
				term := new(big.Int).Mul(big.NewInt(row[j]), prev)
				sum.Add(sum, term)
			}
			next[i] = sum
		}
		values = next
	}
	return values
}

func checkCrane(t *testing.T, ticks int64, got, want []*big.Int) {
	t.Helper()
	if len(got) != len(want) {
		t.Fatalf("got %d fields, want %d", len(got), len(want))
	}
	for i, value := range got {
		if value == nil || value.Cmp(want[i]) != 0 {
			t.Fatalf("ticks %d field %d got %v, want %v", ticks, i, value, want[i])
		}
	}
}

func TestCraneTripsAndPrefixes(t *testing.T) {
	for _, route := range []shuttle{
		{500, 200, 70, 50, 310, 40, 130, 120, 1},
		{-750, 400, 65, 45, 430, 75, 320, 335, 2},
		{245, -100, 144, 155, 290, 35, 90, 75, 0},
		{-301, -223, 100, 100, 350, 56, 201, 201, 1},
	} {
		state, schedule := route.inputs()
		original, steps := route.inputs()
		for ticks := int64(0); ticks <= 32; ticks++ {
			want := literalCrane(original, steps, ticks)
			checkCrane(t, ticks, Advance(state, schedule, ticks), want)
		}

		// After the first trip every eight steps add the same vector.
		// Extrapolate from short literal simulations at each phase.
		for offset := int64(0); offset < 8; offset++ {
			ticks := int64(1_000_000_000_000_000) - offset
			phase := ticks % 8
			before := literalCrane(original, steps, 8+phase)
			after := literalCrane(original, steps, 16+phase)
			want := make([]*big.Int, len(before))
			for i := range want {
				delta := new(big.Int).Sub(after[i], before[i])
				delta.Mul(delta, big.NewInt(ticks/8-1))
				want[i] = new(big.Int).Add(before[i], delta)
			}
			checkCrane(t, ticks, Advance(state, schedule, ticks), want)
		}

		if !slices.Equal(state, original) || len(schedule) != len(steps) {
			t.Fatal("state or schedule changed")
		}
		for i, step := range steps {
			if len(schedule[i]) != len(step) {
				t.Fatal("step length changed")
			}
			for j, row := range step {
				if !slices.Equal(row, schedule[i][j]) {
					t.Fatalf("changed step %d row %d", i, j)
				}
			}
		}
	}
}

func TestCraneHeavyRoute(t *testing.T) {
	route := shuttle{-750, 400, 65, 45, 430, 75, 320, 335, 2}
	state, schedule := route.inputs()
	// Two previous trips and 125 trillion new trips each account for
	// 470 kg of crossings. The measured load adds 15 kg exactly once.
	kg := big.NewInt(58_750_000_000_000_955)
	want := []*big.Int{
		big.NewInt(950), big.NewInt(160), big.NewInt(65), big.NewInt(395),
		new(big.Int).Mul(kg, big.NewInt(750)),
		new(big.Int).Mul(kg, big.NewInt(400)),
		new(big.Int).Mul(kg, big.NewInt(750)),
		big.NewInt(40_000_000_000_000_655),
	}
	const ticks int64 = 1_000_000_000_000_000
	checkCrane(t, ticks, Advance(state, schedule, ticks), want)
}

func TestCraneOpeningMeterCarry(t *testing.T) {
	route := shuttle{-750, 400, 65, 45, 430, 75, 320, 335, 2}
	state, schedule := route.inputs()
	const limit int64 = 1<<63 - 1
	// The opening meter covers two trips. One trip after the final
	// fitting total, the product alone still fits but the sum does not.
	last := (limit/750 - 955) / 470
	for _, trips := range []int64{last, last + 1} {
		want := new(big.Int).Mul(big.NewInt(470*trips+955), big.NewInt(750))
		got := Advance(state, schedule, trips*8)
		if len(got) != 8 || got[4] == nil || got[4].Cmp(want) != 0 {
			t.Fatalf("incorrect bridge reading after %d trips", trips)
		}
		if got[4].IsInt64() != (trips == last) {
			t.Fatalf("wrong side of the signed boundary at %d trips", trips)
		}
	}
}
