package parser

import (
	"bytes"
	"encoding/json"
	"slices"
	"strings"
	"testing"
)

func checkValid(t *testing.T, data []byte, next []int, costs []int64, queries [][2]int64) {
	t.Helper()
	copyOfData := bytes.Clone(data)
	gotNext, gotCosts, gotQueries, ok := Read(data)
	if !bytes.Equal(copyOfData, data) {
		t.Fatal("input changed on a valid request")
	}
	if !ok || gotNext == nil || gotCosts == nil || gotQueries == nil ||
		!slices.Equal(gotNext, next) || !slices.Equal(gotCosts, costs) || !slices.Equal(gotQueries, queries) {
		t.Fatalf("wrong result for %d bytes starting %q, got ok=%v, lengths %d %d %d, expected %d %d %d",
			len(data), data[:min(96, len(data))], ok, len(gotNext), len(gotCosts), len(gotQueries), len(next), len(costs), len(queries))
	}
}

func checkInvalid(t *testing.T, data []byte) {
	t.Helper()
	copyOfData := bytes.Clone(data)
	next, costs, queries, ok := Read(data)
	if !bytes.Equal(copyOfData, data) {
		t.Fatal("input changed on a rejected request")
	}
	if ok || next != nil || costs != nil || queries != nil {
		t.Fatalf("expected failure with three nil slices for %d bytes starting %q", len(data), data[:min(96, len(data))])
	}
}

// Serialization is independent of the reader. The expected slices come
// from construction, so even very large signed values stay exact.
func serialize(t *testing.T, next []int, costs []int64, queries [][2]int64) []byte {
	t.Helper()
	data, err := json.Marshal([3]any{next, costs, queries})
	if err != nil {
		t.Fatal(err)
	}
	return data
}

func TestKnownInputs(t *testing.T) {
	checkValid(t, []byte("[[0],[0],[]]"), []int{0}, []int64{0}, [][2]int64{})
	checkValid(t, []byte("[[1,0],[10,-2],[[0,8],[1,0]]]"),
		[]int{1, 0}, []int64{10, -2}, [][2]int64{{0, 8}, {1, 0}})
	checkValid(t, []byte("\n \t[\r[ -0 ],[-0], \t[ [-0, -0 ] ] ] \r\n"),
		[]int{0}, []int64{0}, [][2]int64{{0, 0}})
	checkValid(t, []byte("[[2,-0,1],[-1000000,0,1000000],[[2,1000000000000000],[-0,-0],[1,999999999999999]]]"),
		[]int{2, 0, 1}, []int64{-1000000, 0, 1000000}, [][2]int64{{2, 1000000000000000}, {0, 0}, {1, 999999999999999}})
	for _, n := range []int{7, 8, 9, 10, 11, 128} {
		next, costs := make([]int, n), make([]int64, n)
		for _, queries := range [][][2]int64{{}, {{0, 0}}, {{0, 0}, {0, 0}}} {
			checkValid(t, serialize(t, next, costs, queries), next, costs, queries)
		}
	}
}

func TestGenerated(t *testing.T) {
	for k := 0; k < 700; k++ {
		n := 1 + k%23
		next, costs, queries := make([]int, n), make([]int64, n), make([][2]int64, (k*7)%31)
		for i := range next {
			next[i] = (i*i + 7*k + 3) % n
			costs[i] = (int64(k)*104729+int64(i)*61331)%2000001 - 1000000
		}
		// The first index is only known to be valid at the final state.
		next[0] = n - 1
		for i := range queries {
			queries[i] = [2]int64{int64((i*5 + k) % n), (int64(k)*1727341869379 + int64(i)*630281) % 1000000000000001}
		}
		if len(queries) > 1 {
			queries[len(queries)-1] = queries[0]
		}
		data := serialize(t, next, costs, queries)
		if k%2 == 1 {
			padded := make([]byte, 0, len(data)*3)
			for _, b := range data {
				switch b {
				case '[', ']', ',':
					padded = append(padded, '\n', ' ', b, '\r', '\t')
				default:
					padded = append(padded, b)
				}
			}
			data = padded
		}
		checkValid(t, data, next, costs, queries)
	}
}

// Move the only bad index through the list, including across the change
// of backing storage. The same index becomes legal with one more state.
func TestFinalStateCount(t *testing.T) {
	for _, n := range []int{1, 2, 7, 8, 9, 17, 64} {
		next, costs := make([]int, n+1), make([]int64, n+1)
		queries := [][2]int64{{0, 1}, {int64(n - 1), 0}}
		for i := range next[:n] {
			next[i] = n
			checkInvalid(t, serialize(t, next[:n], costs[:n], queries))
			checkValid(t, serialize(t, next, costs, queries), next, costs, queries)
			next[i] = 0
		}
		queries[1][0] = int64(n)
		checkInvalid(t, serialize(t, next[:n], costs[:n], queries))
		checkValid(t, serialize(t, next, costs, queries), next, costs, queries)
	}
}

func TestMalformed(t *testing.T) {
	checkInvalid(t, nil)
	for _, input := range []string{
		"", " \n\t\r", "null", "{}", "[]", "[[],[],[]]", "[[0],[0]]", "[[0],[0],[],[]]",
		"[0,[0],[]]", "[[0],0,[]]", "[[0],[0],0]", "[[[0]],[0],[]]", "[[0],[[0]],[]]",
		"[[0],[0],[0,0]]", "[[0],[0],[[[0,0]]]]", "[[0],[0],[[]]]", "[[0],[0],[[0]]]",
		"[[0],[0],[[0,1,2]]]", "[[0],[],[]]", "[[0],[0,0],[]]", "[[1,0],[0],[]]",
		"[[,0],[0],[]]", "[[0,],[0],[]]", "[[0 0],[0,0],[]]", "[[0,,0],[0,0],[]]",
		"[[0][0],[]]", "[[0],,[0],[]]", "[[0],[,0],[]]", "[[0],[0,],[]]",
		"[[0,0],[0 0],[]]", "[[0,0],[0,,0],[]]", "[[0],[0][]]", "[[0],[0],,[]]",
		"[[0],[0],[,]]", "[[0],[0],[[0,0],]]", "[[0],[0],[[0,0][0,0]]]",
		"[[0],[0],[[0 0]]]", "[[0],[0],[[0,,0]]]", "[[0],[0],[[0,0,]]]",
		"[[0],[0],[[0,0],,[0,0]]]", "[[0],[0],[],]", "[[0],[0],[]]]", "[[0],[0],[]][[0],[0],[]]",
		"[[0],[0],[]]\x00", "\x00[[0],[0],[]]", "\xef\xbb\xbf[[0],[0],[]]", "[[0],\v[0],[]]",
		"[[0],[0],\f[]]", "[[0],[0],[]]\u00a0", "[[0],/* comment */[0],[]]", "[[0],[0],[]]//tail",
		"[[-1],[0],[]]", "[[1],[0],[]]", "[[2,0],[0,0],[]]", "[[0,2],[0,0],[]]",
		"[[9,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0],[]]", "[[0,0,0,0,0,0,0,0,9],[0,0,0,0,0,0,0,0,0],[]]",
		"[[0],[-1000001],[]]", "[[0],[1000001],[]]", "[[0],[0],[[-1,0]]]", "[[0],[0],[[1,0]]]",
		"[[0],[0],[[0,-1]]]", "[[0],[0],[[0,1000000000000001]]]", "[[0],[0],[[0,9999999999999999]]]",
		"[[0],[0],[[0,10000000000000000]]]", "[[0],[0],[[0,1000000000000000 0]]]",
		"[[0,0,0,0,0,0,0,0,", "[[0,0,0,0,0,0,0,0,],[0,0,0,0,0,0,0,0],[]]", strings.Repeat("[", 4096),
	} {
		checkInvalid(t, []byte(input))
	}

	// Each malformed spelling must be rejected in all four numeric roles.
	for _, bad := range []string{
		"00", "-00", "01", "-01", "+0", "+1", "-", "--0", "- 0", "-\n1", "0 0", "0.0", ".0", "1.", "1e0", "0E+1",
		"\"0\"", "true", "false", "null", "0\x00", "\xff", "0/*x*/", "0x0", "٠", "18446744073709551616",
		"-18446744073709551616", strings.Repeat("9", 1<<17), "-" + strings.Repeat("7", 1<<17),
	} {
		checkInvalid(t, []byte("[["+bad+"],[0],[]]"))
		checkInvalid(t, []byte("[[0],["+bad+"],[]]"))
		checkInvalid(t, []byte("[[0],[0],[["+bad+",0]]]"))
		checkInvalid(t, []byte("[[0],[0],[[0,"+bad+"]]]"))
	}
}

func TestWhitespaceBytes(t *testing.T) {
	for i := 0; i < 256; i++ {
		b := byte(i)
		for _, data := range [][]byte{
			append([]byte{b}, "[[0],[0],[]]"...),
			append(append([]byte("[[0],"), b), "[0],[]]"...),
			append([]byte("[[0],[0],[]]"), b),
		} {
			if b == 9 || b == 10 || b == 13 || b == 32 {
				checkValid(t, data, []int{0}, []int64{0}, [][2]int64{})
			} else {
				checkInvalid(t, data)
			}
		}
	}
}

func TestTruncation(t *testing.T) {
	data := []byte("[[8,0,2,0,0,0,0,0,1],[-1000000,0,0,0,0,0,0,0,1000000],[[8,1000000000000000],[0,-0]]]")
	checkValid(t, data, []int{8, 0, 2, 0, 0, 0, 0, 0, 1}, []int64{-1000000, 0, 0, 0, 0, 0, 0, 0, 1000000}, [][2]int64{{8, 1000000000000000}, {0, 0}})
	for i := range data {
		checkInvalid(t, data[:i:i])
		checkInvalid(t, append(data[:i:i], bytes.Repeat([]byte{' '}, 64)...))
	}
}

func TestCountLimits(t *testing.T) {
	const limit = 200000
	for _, n := range []int{limit - 1, limit} {
		next, costs, queries := make([]int, n), make([]int64, n), make([][2]int64, n)
		next[0] = n - 1
		costs[0], costs[n-1] = -1000000, 1000000
		queries[0] = [2]int64{int64(n - 1), 1000000000000000}
		queries[n-1] = queries[0]
		checkValid(t, serialize(t, next, costs, queries), next, costs, queries)
	}
	zeros := strings.Repeat("0,", limit-1) + "0"
	checkInvalid(t, []byte("[[0,"+zeros+"],[0,"+zeros+"],[]]"))
	checkInvalid(t, []byte("[["+zeros+"],[0,"+zeros+"],[]]"))
	checkInvalid(t, []byte("[["+zeros+"],["+zeros[2:]+"],[]]"))
	checkInvalid(t, []byte("[[200000,"+zeros[2:]+"],["+zeros+"],[]]"))
	checkInvalid(t, []byte("[[0],[0],["+strings.Repeat("[0,0],", limit)+"[0,0]]]"))
}

func TestByteLimit(t *testing.T) {
	const limit = 16 << 20
	data := bytes.Repeat([]byte{' '}, limit+1)
	copy(data, "[[0],[0],[]]")
	checkValid(t, data[:limit-1], []int{0}, []int64{0}, [][2]int64{})
	checkValid(t, data[:limit], []int{0}, []int64{0}, [][2]int64{})
	checkInvalid(t, data)
}
