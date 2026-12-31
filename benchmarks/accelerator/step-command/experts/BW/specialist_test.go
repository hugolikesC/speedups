package expert

import (
	"math/big"
	"slices"
	"testing"
)

func captureStep(incoming, short, full int64) [][]int64 {
	recent := short + full
	return [][]int64{
		{0, 0, 0, 0, 0, 0, 0, incoming},
		{1, 0, 0, 0, 0, 0, 0, 0},
		{0, 1, 0, 0, 0, 0, 0, 0},
		{0, 0, 1, 0, 0, 0, 0, 0},
		{0, 0, 0, 1, 0, 0, 0, 0},
		{recent, recent, full, full, full, 1, 0, 0},
		{0, 0, 0, 0, 1, 0, 1, 0},
	}
}

func example(p int, unit int64) ([]int64, [][][]int64) {
	state := []int64{unit, 4 * unit, unit + 1, 2 * unit, 3 * unit, 123456, 987654}
	steps := make([][][]int64, p)
	for i := range steps {
		chunk := unit + int64(i*919+337)%(unit+1)
		if i < p/2 {
			steps[i] = captureStep(2*chunk, 3+int64(i%4), 1)
		} else {
			steps[i] = captureStep(chunk, 1+int64(i%2), 2)
		}
	}
	return state, steps
}

// Dense, simultaneous row evaluation only for small horizons.
func literal(state []int64, schedule [][][]int64, ticks int) []int64 {
	x := slices.Clone(state)
	y := make([]int64, len(x))
	for k := 0; k < ticks; k++ {
		for i, row := range schedule[k%len(schedule)] {
			y[i] = row[len(x)]
			for j, v := range x {
				y[i] += row[j] * v
			}
		}
		x, y = y, x
	}
	return x
}

// Supply distinct rows to every call and verify that none changed.
func checked(t *testing.T, state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	t.Helper()
	input := slices.Clone(state)
	steps := make([][][]int64, len(schedule))
	for k, step := range schedule {
		for _, row := range step {
			steps[k] = append(steps[k], slices.Clone(row))
		}
	}
	out := Advance(input, steps, ticks)
	if !slices.Equal(input, state) || len(out) != len(state) {
		t.Fatalf("state changed or wrong result length at %d", ticks)
	}
	for k, step := range schedule {
		if len(steps[k]) != len(step) {
			t.Fatalf("step %d changed size", k)
		}
		for i, row := range step {
			if !slices.Equal(row, steps[k][i]) {
				t.Fatalf("step %d row %d changed", k, i)
			}
		}
	}
	for i, v := range out {
		if v == nil {
			t.Fatalf("nil result at slot %d", i)
		}
	}
	return out
}

func TestCaptureShort(t *testing.T) {
	for _, p := range []int{4, 6, 8} {
		for _, unit := range []int64{512, 3147, 8192} {
			state, steps := example(p, unit)
			for ticks := 0; ticks <= 5+5*p; ticks++ {
				want := literal(state, steps, ticks)
				got := checked(t, state, steps, int64(ticks))
				for i, v := range want {
					if got[i].Cmp(big.NewInt(v)) != 0 {
						t.Fatalf("period %d unit %d tick %d slot %d got %v want %d", p, unit, ticks, i, got[i], v)
					}
				}
			}
		}
	}
}

func TestCaptureUniform(t *testing.T) {
	// With unit 8192 both busy and quiet phases can seal 16384 blocks.
	// There are 17 replay reads per busy tick and 12 per quiet tick.
	const size int64 = 16384
	state := []int64{size, size, size, size, size, 313, 827}
	steps := make([][][]int64, 6)
	for i := range steps {
		if i < 3 {
			steps[i] = captureStep(size, 6, 1)
		} else {
			steps[i] = captureStep(size, 1, 2)
		}
	}
	const maximum int64 = 1<<63 - 1
	complete := (maximum - state[5]) / (87 * size)
	for _, ticks := range []int64{6 * complete, 6 * (complete + 1), 1_000_000_000_000_000} {
		reads := 87 * (ticks / 6)
		if ticks%6 == 4 {
			reads += 3*17 + 12
		}
		replay := new(big.Int).Mul(big.NewInt(reads), big.NewInt(size))
		replay.Add(replay, big.NewInt(state[5]))
		archive := new(big.Int).Mul(big.NewInt(ticks), big.NewInt(size))
		archive.Add(archive, big.NewInt(state[6]))
		got := checked(t, state, steps, ticks)
		for i, v := range got[:5] {
			if v.Cmp(big.NewInt(size)) != 0 {
				t.Fatalf("tick %d buffer %d got %v", ticks, i, v)
			}
		}
		if got[5].Cmp(replay) != 0 || got[6].Cmp(archive) != 0 {
			t.Fatalf("tick %d got %v want replay %v archive %v", ticks, got, replay, archive)
		}
	}
}

func TestCaptureFourPhase(t *testing.T) {
	// The opening buffers are exactly the previous five arrivals.
	// One period reads 16384, 28160, 26624 and 27648 for replay,
	// and 1024, 2048, 3072 and 1536 for the archive.
	state := []int64{1024, 1536, 3072, 2048, 1024, 71, 91}
	steps := [][][]int64{
		captureStep(2048, 3, 1),
		captureStep(3072, 6, 1),
		captureStep(1536, 1, 2),
		captureStep(1024, 2, 2),
	}
	const ticks int64 = 999_999_999_999_999
	const cycles = ticks / 4
	wantReplay := new(big.Int).Mul(big.NewInt(cycles), big.NewInt(98816))
	wantReplay.Add(wantReplay, big.NewInt(71168+71))
	want := []*big.Int{
		big.NewInt(1536), big.NewInt(3072), big.NewInt(2048), big.NewInt(1024), big.NewInt(1536),
		wantReplay, big.NewInt(cycles*7680 + 6144 + 91),
	}
	got := checked(t, state, steps, ticks)
	for i, v := range want {
		if got[i].Cmp(v) != 0 {
			t.Fatalf("slot %d got %v want %v", i, got[i], v)
		}
	}
}

func TestCaptureOpeningCorrection(t *testing.T) {
	// Compare with a ring containing only the incoming size. Relative to
	// that ring, every original size difference is archived once. Replay
	// reads the first slot at rates 5,5,1,1,2 before it leaves, the second
	// at 5,1,1,1 and the remaining three only at rate 1.
	const size int64 = 16384
	state := []int64{32768, 24576, 8192, 16384, 28672, 1000000, 0}
	steps := make([][][]int64, 8)
	for i := range steps {
		if i < 4 {
			steps[i] = captureStep(size, 4, 1)
		} else {
			steps[i] = captureStep(size, 2, 2)
		}
	}
	const ticks int64 = 1_000_000_000_000_000 - 3
	// Four busy phases and one quiet phase follow the full periods.
	const reads = (4*13+4*14)*(ticks/8) + 4*13 + 14
	replay := new(big.Int).Mul(big.NewInt(reads), big.NewInt(size))
	archive := new(big.Int).Mul(big.NewInt(ticks), big.NewInt(size))
	deltaReplay, deltaArchive := state[5], state[6]
	for i, count := range [...]int64{14, 8, 3, 2, 1} {
		deltaReplay += count * (state[i] - size)
		deltaArchive += state[i] - size
	}
	replay.Add(replay, big.NewInt(deltaReplay))
	archive.Add(archive, big.NewInt(deltaArchive))
	got := checked(t, state, steps, ticks)
	for i, v := range got[:5] {
		if v.Cmp(big.NewInt(size)) != 0 {
			t.Fatalf("slot %d got %v want %d", i, v, size)
		}
	}
	if got[5].Cmp(replay) != 0 || got[6].Cmp(archive) != 0 {
		t.Fatalf("got %v want replay %v archive %v", got, replay, archive)
	}
}
