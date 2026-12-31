package parser

import (
	"bytes"
	"encoding/json"
	"slices"
	"strings"
	"testing"
)

func encodeJob(t *testing.T, state []int64, schedule [][][]int64, ticks int64) []byte {
	t.Helper()
	b, err := json.Marshal([3]any{state, schedule, ticks})
	if err != nil {
		t.Fatal(err)
	}
	return b
}

func acceptJob(t *testing.T, b []byte, state []int64, schedule [][][]int64, ticks int64) {
	t.Helper()
	before := bytes.Clone(b)
	x, plan, n, ok := Read(b[:len(b):len(b)])
	if !bytes.Equal(b, before) {
		t.Fatal("valid input modified")
	}
	if !ok || n != ticks || !slices.Equal(x, state) || len(plan) != len(schedule) {
		t.Fatalf("wrong result for dimension %d, steps %d, ticks %d, length %d", len(state), len(schedule), ticks, len(b))
	}
	for i, matrix := range schedule {
		if len(plan[i]) != len(matrix) {
			t.Fatalf("wrong row count in matrix %d", i)
		}
		for j, row := range matrix {
			if !slices.Equal(plan[i][j], row) {
				t.Fatalf("matrix %d row %d yielded %v, want %v", i, j, plan[i][j], row)
			}
		}
	}
}

func rejectJob(t *testing.T, b []byte) {
	t.Helper()
	before := bytes.Clone(b)
	x, plan, n, ok := Read(b[:len(b):len(b)])
	if ok || x != nil || plan != nil || n != 0 {
		t.Fatalf("invalid input returned data, length %d, prefix %q", len(b), b[:min(len(b), 72)])
	}
	if !bytes.Equal(b, before) {
		t.Fatal("invalid input modified")
	}
}

func TestExamples(t *testing.T) {
	zeros := [][][]int64{{{0, 0}}}
	acceptJob(t, []byte("[[0],[[[0,0]]],0]"), []int64{0}, zeros, 0)
	acceptJob(t, []byte("[[-0],[[[-0,-0]]],-0]"), []int64{0}, zeros, 0)
	acceptJob(t, []byte(" \r[\n [ -0 ] ,\t[ [ [ -0 , 0\n] ] ] , -0 ]\t"), []int64{0}, zeros, 0)
	acceptJob(t, []byte("[[3,1],[[[1,0,1],[0,1,-2]]],1000]"), []int64{3, 1},
		[][][]int64{{{1, 0, 1}, {0, 1, -2}}}, 1000)
	acceptJob(t, []byte("[[-1000000],[[[1000000,-1000000]],[[0,1]]],1000000000000000]"),
		[]int64{-1000000}, [][][]int64{{{1000000, -1000000}}, {{0, 1}}}, 1_000_000_000_000_000)
	acceptJob(t, []byte("[[1000000],[[[-1000000,1000000]]],999999999999999]"),
		[]int64{1000000}, [][][]int64{{{-1000000, 1000000}}}, 999_999_999_999_999)
}

func syntheticJob(d, steps, sample int) ([]int64, [][][]int64, int64) {
	v := int64(sample + 1)
	number := func() int64 {
		v = v * 48271 % 2147483647
		if sample%5 == 0 {
			return v % 10
		}
		switch v % 7 {
		case 0:
			return 0
		case 1:
			return 1
		case 2:
			return -1
		case 3:
			return -1000000
		case 4:
			return 1000000
		default:
			return v%2000001 - 1000000
		}
	}
	state := make([]int64, d)
	for i := range state {
		state[i] = number()
	}
	plan := make([][][]int64, steps)
	for i := range plan {
		plan[i] = make([][]int64, d)
		for j := range plan[i] {
			row := make([]int64, d+1)
			for k := range row {
				row[k] = number()
			}
			plan[i][j] = row
		}
	}
	return state, plan, (v * 427901) % 1_000_000_000_000_001
}

func compareJob(t *testing.T, d, steps, sample int) {
	t.Helper()
	x, plan, n := syntheticJob(d, steps, sample)
	b := encodeJob(t, x, plan, n)
	if sample%3 == 0 {
		padded := []byte{'\t'}
		for _, c := range b {
			switch c {
			case '[', ']', ',':
				padded = append(padded, ' ', c, '\r', '\n', '\t')
			default:
				padded = append(padded, c)
			}
		}
		b = padded
	}
	acceptJob(t, b, x, plan, n)
}

func TestGeneratedJobs(t *testing.T) {
	for i := 0; i < 640; i++ {
		compareJob(t, 1+i%5, 1+(i/5)%4, i)
	}
	for d := 1; d <= 16; d++ {
		for steps := 1; steps <= 16; steps++ {
			compareJob(t, d, steps, 1000+16*d+steps)
		}
	}
}

func TestMinimumMatrixEncodings(t *testing.T) {
	// One and two all-zero matrices exercise both sides of the byte
	// bound used to decide whether the opener count is needed.
	for d := 1; d <= 16; d++ {
		x := make([]int64, d)
		matrix := make([][]int64, d)
		for j := range matrix {
			matrix[j] = make([]int64, d+1)
		}
		for _, plan := range [][][][]int64{{matrix}, {matrix, matrix}} {
			acceptJob(t, encodeJob(t, x, plan, 0), x, plan, 0)
		}
	}
}

func TestAllowedWhitespaceBytes(t *testing.T) {
	b := []byte("[[0],[[[0,0]]],0] ")
	for v := 0; v < 256; v++ {
		b[len(b)-1] = byte(v)
		switch v {
		case 9, 10, 13, 32:
			acceptJob(t, b, []int64{0}, [][][]int64{{{0, 0}}}, 0)
			rejectJob(t, []byte("[[-"+string(rune(v))+"0],[[[0,0]]],0]"))
		default:
			rejectJob(t, b)
		}
	}
}

func TestNumberRejections(t *testing.T) {
	invalid := []string{
		"", " ", "-", "+", "+1", "+0", "00", "01", "00000", "-00", "-01", "--1",
		"- 1", "-\t0", "1 0", "1\n2", "1_0", "0x10", "1.0", "0.", ".5",
		"2e0", "1E+3", "0e-9", "NaN", "Infinity", "null", "true", "false", "\"1\"",
		"{}", "[]", "\u0661", "1\f", "\v0", "\x000", "1\xff",
		"18446744073709551616", "-9223372036854775808",
		strings.Repeat("9", 120000), "-" + strings.Repeat("0", 120000),
	}
	for _, s := range invalid {
		rejectJob(t, []byte("[["+s+"],[[[0,0]]],0]"))
		rejectJob(t, []byte("[[0],[[["+s+",0]]],0]"))
		rejectJob(t, []byte("[[0],[[[0,"+s+"]]],0]"))
		rejectJob(t, []byte("[[0],[[[0,0]]],"+s+"]"))
	}
	for _, s := range []string{"1000001", "-1000001", "9999999", "-9999999"} {
		rejectJob(t, []byte("[["+s+"],[[[0,0]]],0]"))
		rejectJob(t, []byte("[[0],[[[0,"+s+"]]],0]"))
	}
	for _, s := range []string{"-1", "-1000000000000000", "1000000000000001", "9999999999999999"} {
		rejectJob(t, []byte("[[0],[[[0,0]]],"+s+"]"))
	}
}

func TestPunctuation(t *testing.T) {
	rejectJob(t, nil)
	for _, s := range []string{
		"null", "[]", "[[],[],0]", "[[0],[],0]", "[[0],[[]],0]", "[[0],[[[]]],0]",
		"[[0],[[[0,0]]]]", "[[0],[[[0,0]]],0,1]", "[[0],[[[0,0]]],0,]",
		"[[0,],[[[0,0]]],0]", "[[0],[[[0,0,]]],0]", "[[0],[[[0,0],]],0]",
		"[[0],[[[0,0]],],0]", "[[0],[[[0,0]]],[0]]", "[[[0]],[[[0,0]]],0]",
		"[[0],[[[[0,0]]]],0]", "[[0],[[0,0]],0]", "[[0],[[[0,0]]],0] []",
		"[[0],[[[0,0]]],0]//end", "[[0],/*step*/[[[0,0]]],0]",
		"\ufeff[[0],[[[0,0]]],0]", "[[0],[[[0,0]]],0]\u00a0", "[[0],[[[0,0]]],0]\x00",
		"[[0],[[[0,0]]] 0]", "[[0] [[[0,0]]],0]", "[[0],[[[0,0]][[0,0]]],0]",
		"[[0,0],[[[1,0,0][0,1,0]]],0]",
		strings.Repeat("[", 120000), "[[0],[" + strings.Repeat("[", 120000),
	} {
		rejectJob(t, []byte(s))
	}
	full := []byte("[[3,-1],[[[1,0,1],[0,1,-2]],[[0,1,0],[-1,0,12]]],12345]")
	for i, c := range full {
		rejectJob(t, full[:i:i])
		if c == '[' || c == ']' || c == ',' {
			bad := bytes.Clone(full)
			bad[i] = ' '
			rejectJob(t, bad)
		}
	}
}

func TestArrayLengths(t *testing.T) {
	for _, dims := range [][2]int{{0, 1}, {17, 1}, {1, 0}, {1, 17}, {16, 17}} {
		state, plan, n := syntheticJob(dims[0], dims[1], 24)
		rejectJob(t, encodeJob(t, state, plan, n))
	}
	for _, d := range []int{1, 2, 16} {
		for _, extra := range []int{-1, 1} {
			state, plan, n := syntheticJob(d, 2, 41)
			plan[1][d-1] = make([]int64, d+1+extra)
			rejectJob(t, encodeJob(t, state, plan, n))
			plan[1] = make([][]int64, d+extra)
			for i := range plan[1] {
				plan[1][i] = make([]int64, d+1)
			}
			rejectJob(t, encodeJob(t, state, plan, n))
		}
	}
}

func TestWireLimit(t *testing.T) {
	const limit = 128 * 1024
	x, plan, n := syntheticJob(16, 16, 136)
	base := encodeJob(t, x, plan, n)
	for _, length := range []int{limit - 1, limit, limit + 1} {
		b := append(bytes.Repeat([]byte(" "), length-len(base)), base...)
		if length <= limit {
			acceptJob(t, b, x, plan, n)
		} else {
			rejectJob(t, b)
		}
	}
	// Fill the schedule with legal padding. The result still needs
	// only one state field and one short row.
	prefix, suffix := "[[0],[", "[[0,0]]],0]"
	padded := prefix + strings.Repeat("\t", limit-len(prefix)-len(suffix)) + suffix
	acceptJob(t, []byte(padded), []int64{0}, [][][]int64{{{0, 0}}}, 0)
}

func TestSeparateStorage(t *testing.T) {
	for _, shape := range [][2]int{{1, 1}, {1, 2}, {2, 1}, {2, 3}, {16, 16}} {
		state, plan, n := syntheticJob(shape[0], shape[1], 17)
		input := encodeJob(t, state, plan, n)
		before := bytes.Clone(input)
		x, a, _, ok := Read(input)
		y, b, _, again := Read(input)
		if !ok || !again {
			t.Fatal("job rejected")
		}
		if cap(x) != len(x) || cap(a) != len(a) || cap(a[0]) != len(a[0]) || cap(a[0][0]) != len(a[0][0]) {
			t.Fatal("slice capacity exposes adjacent storage")
		}
		x[0]++
		if a[0][0][0] != plan[0][0][0] {
			t.Fatal("state shares storage with a row")
		}
		a[0][0][0]--
		for i := range a {
			for j := range a[i] {
				if (i != 0 || j != 0) && !slices.Equal(a[i][j], plan[i][j]) {
					t.Fatal("matrix rows overlap")
				}
			}
		}
		if y[0] != state[0] || b[0][0][0] != plan[0][0][0] || !bytes.Equal(before, input) {
			t.Fatal("a result changed the input or another result")
		}
	}
}
