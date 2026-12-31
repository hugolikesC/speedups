package parser

import (
	"bytes"
	"encoding/json"
	"math/rand"
	"slices"
	"strings"
	"testing"
)

func accept(t *testing.T, raw []byte, state []int64, matrices [][][]int64, ticks int64) {
	t.Helper()
	original := bytes.Clone(raw)
	got, schedule, count, ok := Read(raw)
	if !bytes.Equal(raw, original) {
		t.Fatal("valid input mutated")
	}
	if !ok || !slices.Equal(got, state) || len(schedule) != len(matrices) || count != ticks {
		t.Fatalf("incorrect read for %d bytes, dimension %d, steps %d, ticks %d", len(raw), len(state), len(matrices), ticks)
	}
	for s, step := range matrices {
		if len(schedule[s]) != len(step) {
			t.Fatalf("matrix %d has the wrong row count", s)
		}
		for r, row := range step {
			if !slices.Equal(schedule[s][r], row) {
				t.Fatalf("matrix %d row %d got %v want %v", s, r, schedule[s][r], row)
			}
		}
	}
}

func reject(t *testing.T, raw []byte) {
	t.Helper()
	original := bytes.Clone(raw)
	state, schedule, ticks, ok := Read(raw)
	if !bytes.Equal(original, raw) {
		t.Fatal("invalid input mutated")
	}
	if ok || state != nil || schedule != nil || ticks != 0 {
		t.Fatalf("bad rejection for %d bytes starting %q", len(raw), raw[:min(len(raw), 96)])
	}
}

func encode(t *testing.T, x []int64, matrices [][][]int64, ticks int64) []byte {
	t.Helper()
	data, err := json.Marshal([3]any{x, matrices, ticks})
	if err != nil {
		t.Fatal(err)
	}
	return data
}

func example(rng *rand.Rand, d, steps int) ([]int64, [][][]int64) {
	choices := [...]int64{0, 0, -1, 1, 9, 10, -999999, -1000000, 1000000}
	value := func() int64 {
		if rng.Intn(3) != 0 {
			return choices[rng.Intn(len(choices))]
		}
		return int64(rng.Intn(2000001)) - 1000000
	}
	state := make([]int64, d)
	for i := range state {
		state[i] = value()
	}
	matrices := make([][][]int64, steps)
	for i := range matrices {
		matrices[i] = make([][]int64, d)
		for j := range matrices[i] {
			row := make([]int64, d+1)
			for k := range row {
				row[k] = value()
			}
			matrices[i][j] = row
		}
	}
	return state, matrices
}

// Add whitespace only at structural boundaries. Signed zero has the same
// value as the zero emitted by the independent JSON serializer.
func spaceOut(data []byte, rng *rand.Rand) []byte {
	blanks := [...]string{"", "", " ", "  ", "\n", "\r\n", "\t", " \t\r\n"}
	out := make([]byte, 0, len(data)*2)
	for i, c := range data {
		switch c {
		case ',', '[', ']':
			out = append(out, blanks[rng.Intn(len(blanks))]...)
			out = append(out, c)
			out = append(out, blanks[rng.Intn(len(blanks))]...)
		default:
			if c == '0' && i > 0 && (data[i-1] == '[' || data[i-1] == ',') && rng.Intn(2) == 0 {
				out = append(out, '-')
			}
			out = append(out, c)
		}
	}
	return out
}

func TestKnownInputs(t *testing.T) {
	accept(t, []byte("[[0],[[[0,0]]],0]"), []int64{0}, [][][]int64{{{0, 0}}}, 0)
	accept(t, []byte("[[3,1],[[[1,0,1],[0,1,-2]]],1000]"),
		[]int64{3, 1}, [][][]int64{{{1, 0, 1}, {0, 1, -2}}}, 1000)
	accept(t, []byte(" \r[\t[ -0 ] , [ [ [ -0, -0 ] ] ] , -0 \n]\t"),
		[]int64{0}, [][][]int64{{{0, 0}}}, 0)
	accept(t, []byte("[[-1000000],[[[1000000,-1000000]]],1000000000000000]"),
		[]int64{-1000000}, [][][]int64{{{1000000, -1000000}}}, 1000000000000000)
	accept(t, []byte("[[0],[[[1,2]],[[3,4]]],0]"), []int64{0}, [][][]int64{{{1, 2}}, {{3, 4}}}, 0)
}

func TestGenerated(t *testing.T) {
	rng := rand.New(rand.NewSource(24681))
	for i := 0; i < 600; i++ {
		state, matrices := example(rng, 1+i%6, 1+(i/6)%5)
		ticks := rng.Int63n(1_000_000_000_000_001)
		switch i % 7 {
		case 0:
			ticks = 0
		case 1:
			ticks = 1_000_000_000_000_000
		}
		raw := encode(t, state, matrices, ticks)
		accept(t, raw, state, matrices, ticks)
		accept(t, spaceOut(raw, rng), state, matrices, ticks)
	}
}

func TestShortestMatrices(t *testing.T) {
	// A one-matrix input needs no preliminary bracket count. Adding
	// a second shortest matrix reaches the counting threshold exactly.
	for d := 1; d <= 16; d++ {
		state := make([]int64, d)
		rows := make([][]int64, d)
		for i := range rows {
			rows[i] = make([]int64, d+1)
			rows[i][i] = 1
		}
		for _, count := range []int{1, 2, 16} {
			matrices := make([][][]int64, count)
			for i := range matrices {
				matrices[i] = rows
			}
			raw := encode(t, state, matrices, 0)
			accept(t, raw, state, matrices, 0)
			reject(t, raw[:len(raw)-1])
		}
	}
}

func TestCapacityEdges(t *testing.T) {
	rng := rand.New(rand.NewSource(71))
	for _, shape := range [][2]int{{1, 16}, {16, 1}, {16, 16}} {
		state, matrices := example(rng, shape[0], shape[1])
		raw := encode(t, state, matrices, 42)
		accept(t, raw, state, matrices, 42)
		padded := append(raw, bytes.Repeat([]byte{' '}, 131072-len(raw))...)
		accept(t, padded, state, matrices, 42)
		reject(t, append(padded, '\t'))
	}
	for _, shape := range [][2]int{{0, 1}, {1, 0}, {17, 1}, {1, 17}, {16, 17}, {17, 16}} {
		state, matrices := example(rng, shape[0], shape[1])
		reject(t, encode(t, state, matrices, 5))
	}
	for _, d := range []int{1, 2, 16} {
		state, matrices := example(rng, d, 2)
		row := matrices[1][0]
		matrices[1][0] = row[:d]
		reject(t, encode(t, state, matrices, 9))
		matrices[1][0] = append(row, 0)
		reject(t, encode(t, state, matrices, 9))
		matrices[1][0] = row
		matrices[0] = append(matrices[0], row)
		reject(t, encode(t, state, matrices, 9))
		matrices[1] = matrices[1][1:]
		// Correct total bracket count, but rows assigned to the wrong matrix.
		reject(t, encode(t, state, matrices, 9))
		matrices[0] = matrices[0][:d]
		reject(t, encode(t, state, matrices, 9))
	}
}

func TestNumbers(t *testing.T) {
	for _, bad := range []string{
		"", "-", "--1", "+0", "+1", "00", "01", "-00", "-01", "- 1", "-\n0",
		"1 0", "1\t0", "1.", ".0", "-.1", "1.00", "5E2", "1e-2", "2e+0",
		"1_0", "0x10", "null", "true", "false", "NaN", "[]", "{}", "\"0\"",
		"\x000", "1\x00", "\v7", "\f1", "\u00a01", "\uff11", "\u22121",
		"9223372036854775807", "-9223372036854775808", "18446744073709551616",
		strings.Repeat("9", 100000), "-1" + strings.Repeat("0", 100000),
	} {
		reject(t, []byte("[["+bad+"],[[[1,2]]],19]"))
		reject(t, []byte("[[1],[[["+bad+",2]]],19]"))
		reject(t, []byte("[[1],[[[1,"+bad+"]]],19]"))
		reject(t, []byte("[[1],[[[1,2]]],"+bad+"]"))
	}
	for _, bad := range []string{"1000001", "-1000001"} {
		reject(t, []byte("[["+bad+"],[[[1,2]]],19]"))
		reject(t, []byte("[[1],[[["+bad+",2]]],19]"))
		reject(t, []byte("[[1],[[[1,"+bad+"]]],19]"))
	}
	for _, bad := range []string{"-1", "-1000000000000000", "1000000000000001"} {
		reject(t, []byte("[[1],[[[1,2]]],"+bad+"]"))
	}
}

func TestStructure(t *testing.T) {
	reject(t, nil)
	for _, bad := range []string{
		"", "[]", "null", "{}", "[[],[],0]", "[[1],[],0]", "[[1],[[]],0]",
		"[[1],[[1,2]],0]", "[[1],[[[[1,2]]]],0]", "[[[1]],[[[1,2]]],0]",
		"[[1,],[[[1,2]]],0]", "[[1],[[[1,2,]]],0]", "[[1],[[[1,2],]],0]",
		"[[1],[[[1,2]],],0]", "[[1],[[[1,2]]],0,]", "[[1],[[[1,2]]],0,1]",
		"[[1],[[[1,2]]],[0]]", "[[1],[[[1,2]]],/*note*/0]",
		"[[1],null,0]", "[[1],[[[1,2]]] 0]", "[[1] [[ [1,2] ]],0]",
		strings.Repeat("[", 131072), strings.Repeat(" ", 131072),
	} {
		reject(t, []byte(bad))
	}
	raw := []byte("[[1,-2],[[[1,0,3],[0,1,4]],[[1,0,5],[0,1,-6]]],700]")
	for i, ch := range raw {
		reject(t, raw[:i:i])
		if ch == '[' || ch == ']' || ch == ',' {
			for _, replacement := range []byte{'[', ']', ',', ':', ' ', 0, 0xff} {
				if ch != replacement {
					changed := bytes.Clone(raw)
					changed[i] = replacement
					reject(t, changed)
				}
			}
		}
	}
	for _, extra := range []string{"0", "[]", "\x00", "\xff", "\v", "\f", "\ufeff", "//note", "\n /*comment*/"} {
		reject(t, []byte(string(raw)+extra))
		reject(t, []byte(extra+string(raw)))
	}
}

func TestIndependentBacking(t *testing.T) {
	raw := []byte("[[1],[[[2,3]],[[4,5]]],6]")
	state, m, ticks, ok := Read(raw)
	if !ok || ticks != 6 {
		t.Fatal("could not parse independent-row fixture")
	}
	other, copyOfM, _, ok := Read(raw)
	if !ok {
		t.Fatal("second read failed")
	}
	clear(raw)
	state[0] = 99
	state = append(state, 100)
	if m[0][0][0] != 2 || other[0] != 1 {
		t.Fatal("state storage crossed a boundary")
	}
	m[0][0][1] = 77
	m[0][0] = append(m[0][0], 88)
	m[0] = append(m[0], []int64{7, 8})
	if m[1][0][0] != 4 || copyOfM[0][0][1] != 3 || len(state) != 2 {
		t.Fatal("rows, matrices or reads overlap")
	}
}
