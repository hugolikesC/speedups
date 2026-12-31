package parser

import (
	"bytes"
	"encoding/json"
	"math/rand"
	"slices"
	"strings"
	"testing"
)

func encoded(t *testing.T, initial []int64, schedule [][][]int64, ticks int64) []byte {
	t.Helper()
	data, err := json.Marshal([]any{initial, schedule, ticks})
	if err != nil {
		t.Fatal(err)
	}
	return data
}

func accept(t *testing.T, data []byte, initial []int64, schedule [][][]int64, ticks int64) {
	t.Helper()
	before := bytes.Clone(data)
	state, matrices, steps, ok := Read(data)
	if !bytes.Equal(before, data) {
		t.Fatal("valid input changed")
	}
	if !ok || !slices.Equal(state, initial) || steps != ticks || len(matrices) != len(schedule) {
		t.Fatalf("wrong header or schedule length for %q", data[:min(80, len(data))])
	}
	for i, matrix := range schedule {
		if len(matrices[i]) != len(matrix) {
			t.Fatalf("wrong height at matrix %d", i)
		}
		for j, row := range matrix {
			if !slices.Equal(matrices[i][j], row) {
				t.Fatalf("matrix %d row %d gave %v, want %v", i, j, matrices[i][j], row)
			}
		}
	}
}

func reject(t *testing.T, data []byte) {
	t.Helper()
	before := bytes.Clone(data)
	state, schedule, ticks, ok := Read(data)
	if ok || state != nil || schedule != nil || ticks != 0 {
		t.Fatalf("accepted or leaked partial output for %q", data[:min(80, len(data))])
	}
	if !bytes.Equal(before, data) {
		t.Fatal("invalid input changed")
	}
}

func sample(r *rand.Rand, d, count int) ([]int64, [][][]int64) {
	row := func(size int) []int64 {
		values := make([]int64, size)
		for i := range values {
			switch r.Intn(8) {
			case 0:
				values[i] = -1000000
			case 1:
				values[i] = 1000000
			case 2, 3:
				values[i] = 0
			case 4, 5:
				values[i] = int64(r.Intn(19) - 9)
			default:
				values[i] = int64(r.Intn(2000001) - 1000000)
			}
		}
		return values
	}
	initial := row(d)
	schedule := make([][][]int64, count)
	for i := range schedule {
		schedule[i] = make([][]int64, d)
		for j := range schedule[i] {
			schedule[i][j] = row(d + 1)
		}
	}
	return initial, schedule
}

func TestKnownDocuments(t *testing.T) {
	accept(t, []byte("[[0],[[[0,0]]],0]"), []int64{0}, [][][]int64{{{0, 0}}}, 0)
	accept(t, []byte("[[-0],[[[-0,-0]]],-0]"), []int64{0}, [][][]int64{{{0, 0}}}, 0)
	accept(t, []byte("[[0],[[[0,0]],[[0,0]]],0]"), []int64{0}, [][][]int64{{{0, 0}}, {{0, 0}}}, 0)
	accept(t, []byte("[[3,1],[[[1,0,1],[0,1,-2]]],1000]"),
		[]int64{3, 1}, [][][]int64{{{1, 0, 1}, {0, 1, -2}}}, 1000)
	accept(t, []byte("\t[\r[ -1000000 , 1000000 ], [ [ [ -0,1, -1000000 ],\n [1000000,0,7] ] ], 1000000000000000 ]\r\n"),
		[]int64{-1000000, 1000000}, [][][]int64{{{0, 1, -1000000}, {1000000, 0, 7}}}, 1000000000000000)
}

func TestGeneratedDocuments(t *testing.T) {
	r := rand.New(rand.NewSource(7312403))
	spaced := strings.NewReplacer("[", " [\t", "]", "\r] ", ",", " ,\n")
	for i := 0; i < 640; i++ {
		initial, schedule := sample(r, 1+i%5, 1+(i/5)%4)
		ticks := r.Int63n(1000000000000001)
		switch i % 7 {
		case 0:
			ticks = 0
		case 1:
			ticks = 1
		case 2:
			ticks = 1000000000000000
		}
		data := encoded(t, initial, schedule, ticks)
		if i%3 == 0 {
			data = []byte(spaced.Replace(string(data)))
		}
		accept(t, data, initial, schedule, ticks)
	}
}

func TestTokenBytes(t *testing.T) {
	// The space after the root opener can only be JSON whitespace.
	// The single tick character must be an ASCII digit.
	gap := []byte("[ [0],[[[0,0]]],0]")
	tick := []byte("[[0],[[[0,0]]],0]")
	initial, schedule := []int64{0}, [][][]int64{{{0, 0}}}
	for code := 0; code <= 255; code++ {
		gap[1] = byte(code)
		switch code {
		case ' ', '\n', '\r', '\t':
			accept(t, gap, initial, schedule, 0)
		default:
			reject(t, gap)
		}
		tick[len(tick)-2] = byte(code)
		if code >= '0' && code <= '9' {
			accept(t, tick, initial, schedule, int64(code-'0'))
		} else {
			reject(t, tick)
		}
	}
}

func TestShapeAndByteLimits(t *testing.T) {
	r := rand.New(rand.NewSource(721))
	for _, d := range []int{1, 2, 15, 16, 17} {
		for _, count := range []int{0, 1, 15, 16, 17} {
			initial, schedule := sample(r, d, count)
			data := encoded(t, initial, schedule, 1)
			if d > 16 || count == 0 || count > 16 {
				reject(t, data)
			} else {
				accept(t, data, initial, schedule, 1)
			}
		}
	}

	initial, schedule := sample(r, 16, 16)
	const size = 128 * 1024
	data := encoded(t, initial, schedule, 1000000000000000)
	padded := append(bytes.Repeat([]byte{' '}, size-len(data)), data...)
	accept(t, padded[1:], initial, schedule, 1000000000000000)
	accept(t, padded, initial, schedule, 1000000000000000)
	reject(t, append(padded, '\n'))
	short := []byte("[[0],[[[0,0]]],-0]")
	trailing := append(short, bytes.Repeat([]byte{'\t'}, size-len(short))...)
	accept(t, trailing, []int64{0}, [][][]int64{{{0, 0}}}, 0)
	trailing[size-1] = 0
	reject(t, trailing)

	// A malformed value can also occur at the last row of the last matrix.
	schedule[15][15][16] = -1000001
	reject(t, encoded(t, initial, schedule, 0))
	schedule[15][15] = schedule[15][15][:16]
	reject(t, encoded(t, initial, schedule, 0))
}

func TestInvalidNumbers(t *testing.T) {
	templates := []string{
		"[[?],[[[1,2]]],0]",
		"[[3],[[[?,2]]],0]",
		"[[3],[[[1,?]]],0]",
		"[[3],[[[1,2]]],?]",
	}
	for _, bad := range []string{
		"", "-", "--1", "-+0", "+0", "+1", "- 0", "-\n1", "0 1", "2\t3",
		"00", "01", "-00", "-01", "1.0", "-0.0", ".5", "0.", "1e0", "1E+2",
		"-1e-2", "1_0", "0xF", "false", "true", "null", "NaN", "Inf", "\"42\"",
		"1000000000000001", "-9223372036854775808", "18446744073709551616",
		"\u22121", "\uff11", "0\x00", "0/*x*/", "[]", "{}", "[1]",
		strings.Repeat("9", 100000), "-" + strings.Repeat("0", 100000),
	} {
		for _, model := range templates {
			reject(t, []byte(strings.Replace(model, "?", bad, 1)))
		}
	}
	for _, bad := range []string{"-1000001", "1000001"} {
		for _, model := range templates[:3] {
			reject(t, []byte(strings.Replace(model, "?", bad, 1)))
		}
	}
	reject(t, []byte("[[0],[[[0,0]]],-1]"))
}

func TestInvalidStructure(t *testing.T) {
	for _, bad := range []string{
		"", "[]", "null", "{}", "[[],[],0]", "[[],[[[1]]],0]",
		"[[0],[],0]", "[[0],[[]],0]", "[[0],[[[]]],0]", "[[0],[[[1]]],0]",
		"[[0],[[[1,2,3]]],0]", "[[0],[[[1,2],[3,4]]],0]",
		"[[1,2],[[[1,2,3]],[[1,2,3],[1,2,3],[1,2,3]]],0]",
		"[[1,2],[[[1,2],[3,4,5,6]]],0]", "[[[0]],[[[1,2]]],0]",
		"[[1],[[[[1,2]]]],0]", "[[1],[[1,2]],0]", "[[1],[[[1,2]]],[0]]",
		"[[0,],[[[1,2]]],0]", "[[0],[[[1,2,]]],0]", "[[0],[[[1,2],]],0]",
		"[[0],[[[1,2]],],0]", "[[0],[[[1,2]]],0,]", "[[0],[[[1,2]]],0,7]",
		"[[1],[[[2,3]]]]", "[[1],[[[2,3]]],/*skip*/0]", "[[1],[[[2,3]]],0]//",
		strings.Repeat("[", 64000) + strings.Repeat("]", 64000),
		"[[0],[" + strings.Repeat("[", 32000) + strings.Repeat("]", 32000) + "],0]",
	} {
		reject(t, []byte(bad))
	}
	good := []byte("[[1,-2],[[[1,0,-1],[0,1,2]],[[2,0,0],[0,-2,0]]],1234]")
	for i, b := range good {
		reject(t, good[:i])
		if b == '[' || b == ']' || b == ',' {
			altered := bytes.Clone(good)
			altered[i] = ' '
			reject(t, altered)
			altered[i] = ':'
			reject(t, altered)
		}
	}
	for _, extra := range []string{"\x00", "\v", "\f", "\u00a0", "\ufeff", "[]", "x", "\xff"} {
		reject(t, []byte(extra+string(good)))
		reject(t, []byte(string(good)+extra))
	}
}

func TestIndependentStorage(t *testing.T) {
	data := []byte("[[1],[[[2,3]],[[4,5]]],6]")
	a, m, _, ok := Read(data)
	b, n, _, again := Read(data)
	if !ok || !again {
		t.Fatal("failed to read two independent copies")
	}
	a[0], m[0][0][0] = 99, -7
	data[2] = '8'
	if b[0] != 1 || n[0][0][0] != 2 || n[1][0][1] != 5 || m[1][0][0] != 4 {
		t.Fatal("returned values alias input or another result")
	}
}
