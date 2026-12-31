package parser

import (
	"bytes"
	"encoding/json"
	"slices"
	"strings"
	"testing"
)

func accept(t *testing.T, data []byte, states []int, costs []int64, pairs [][2]int64) {
	t.Helper()
	original := bytes.Clone(data)
	x, y, q, ok := Read(data)
	if !bytes.Equal(data, original) {
		t.Fatal("input changed")
	}
	if !ok || x == nil || y == nil || q == nil || !slices.Equal(x, states) || !slices.Equal(y, costs) || !slices.Equal(q, pairs) {
		t.Fatalf("wrong result for %d input bytes", len(data))
	}
	if len(x) != cap(x) || len(y) != cap(y) || len(q) != cap(q) {
		t.Fatal("spare capacity retained in result")
	}
}

func reject(t *testing.T, data []byte) {
	t.Helper()
	original := bytes.Clone(data)
	x, y, q, ok := Read(data)
	if !bytes.Equal(data, original) {
		t.Fatal("bad input changed")
	}
	if ok || x != nil || y != nil || q != nil {
		t.Fatalf("accepted malformed input or returned partial slices for %.80q", data)
	}
}

func TestCompactAndSignedZero(t *testing.T) {
	accept(t, []byte("[[0],[0],[]]"), []int{0}, []int64{0}, [][2]int64{})
	accept(t, []byte("[[0,0],[0,0],[]]"), []int{0, 0}, []int64{0, 0}, [][2]int64{})
	accept(t, []byte("[[0],[0],[[0,0],[0,0]]]"), []int{0}, []int64{0}, [][2]int64{{0, 0}, {0, 0}})
	accept(t, []byte(" \r\n[ [ -0 ] ,\t[ -0 ], [ [ -0 , -0 ] ] ]\n"),
		[]int{0}, []int64{0}, [][2]int64{{0, 0}})
	accept(t, []byte("[[1,-0],[-1000000,1000000],[[1,1000000000000000],[0,1],[1,-0]]]"),
		[]int{1, 0}, []int64{-1000000, 1000000}, [][2]int64{{1, 1000000000000000}, {0, 1}, {1, 0}})
}

// Insert whitespace only around punctuation. Change complete zero tokens
// to negative zero in some encodings without touching longer numbers.
func decorate(encoded []byte, seed int) []byte {
	if seed%4 == 0 {
		return encoded
	}
	padding := []string{"", " ", "\t", "\r\n", " \r\n\t "}
	result := make([]byte, 0, len(encoded)*2)
	for i, c := range encoded {
		if c == '[' || c == ']' || c == ',' {
			result = append(result, padding[(seed+i)%len(padding)]...)
			result = append(result, c)
			result = append(result, padding[(seed+3*i)%len(padding)]...)
			continue
		}
		if c == '0' && i > 0 && (encoded[i-1] == '[' || encoded[i-1] == ',') && seed%2 != 0 {
			result = append(result, '-')
		}
		result = append(result, c)
	}
	return result
}

func TestGeneratedInputs(t *testing.T) {
	for seed := 0; seed < 640; seed++ {
		n := 1 + (seed*5+seed/13)%19
		m := (seed*9 + seed/7) % 17
		states := make([]int, n)
		costs := make([]int64, n)
		queries := make([][2]int64, m)
		for i := range states {
			states[i] = (17*i + 3*seed) % n
			costs[i] = int64((seed*7919+i*317)%2000001) - 1000000
			if (i+seed)%4 == 0 {
				costs[i] = 0
			}
		}
		for i := range queries {
			start := int64((i*7 + seed) % n)
			steps := int64(seed+1)*1_000_000_000_000 + int64(i)
			switch (seed + i) % 5 {
			case 0:
				steps = 0
			case 1:
				steps = 1
			case 2:
				steps = 1_000_000_000_000_000
			}
			queries[i] = [2]int64{start, steps}
		}
		raw, err := json.Marshal([]any{states, costs, queries})
		if err != nil {
			t.Fatal(err)
		}
		accept(t, decorate(raw, seed), states, costs, queries)
	}
}

func TestSyntaxAndBounds(t *testing.T) {
	invalid := []string{
		"", " ", "null", "[]", "{}", "[[0],[1]]", "[[],[],[]]", "[[0],[],[]]",
		"[[0,0],[1],[]]", "[[0],[1,2],[]]", "[[0],[1],[],[]]", "[[0],[1],[],]",
		"[[0],[1],[]]x", "[[0],[1],[]] []", "[[0],[1],[]]\x00", "\x00[[0],[1],[]]",
		"[[0],[1],[]]\v", "[[0],[1],[]]\f", "\ufeff[[0],[1],[]]", "\u00a0[[0],[1],[]]",
		"[[0] [1],[]]", "[[0],[1] []]", "[[0 0],[1,1],[]]", "[[0,0],[1 1],[]]",
		"[[0,],[1],[]]", "[[0],[1,],[]]", "[[,0],[1],[]]", "[[0],[,1],[]]",
		"[[0,,0],[1,1],[]]", "[[0,0],[1,,2],[]]", "[[[0]],[1],[]]", "[[0],[[1]],[]]",
		"[[0],[1],null]", "[[0],[1],[0,0]]", "[[0],[1],[[]]]", "[[0],[1],[[0]]]",
		"[[0],[1],[[0,0,0]]]", "[[0],[1],[[0,0,]]]", "[[0],[1],[[0,0],]]",
		"[[0],[1],[[0,0][0,1]]]", "[[0],[1],[[0,0],,[0,1]]]", "[[0],[1],[[0 1]]]",
		"[[0],[1],[[[0],1]]]", "[[0],[1],[[0,[1]]]]", "[[0],[1],[[0,0],1]]",
		"[[1],[0],[]]", "[[0,2],[1,2],[]]", "[[2,1],[1,2],[]]", "[[-1],[0],[]]",
		"[[0,-1],[0,1],[]]", "[[0],[1000001],[]]", "[[0],[-1000001],[]]",
		"[[0,0],[0,-1000001],[]]", "[[0],[0],[[1,0]]]", "[[0],[0],[[-1,0]]]",
		"[[0],[0],[[0,-1]]]", "[[0],[0],[[0,1000000000000001]]]",
		"[[0],[0],[[0,0],[1,0]]]", "[[0],[0],[[0,0],[0,-1]]]",
		"[[0],[0],[[0,9223372036854775807]]]", "[[0],[0],[[0,18446744073709551616]]]",
		"[[0],/*note*/[0],[]]", "[[0],[0],[]]//note", "[[0],\v[0],[]]", "[[0],[0],[]]]",
	}
	for _, s := range invalid {
		reject(t, []byte(s))
	}
	tokens := []string{"00", "-00", "01", "-01", "-", "+0", "+1", "--1", "- 0", "-\t1", "1 2", "1.0", "-0.0", "1e0", "1E+1", "0x0", "1_0", "true", "null", "\"0\"", "NaN", "\u0660"}
	for _, s := range tokens {
		reject(t, []byte("[["+s+"],[1],[]]"))
		reject(t, []byte("[[0],["+s+"],[]]"))
		reject(t, []byte("[[0],[1],[["+s+",1]]]"))
		reject(t, []byte("[[0],[1],[[0,"+s+"]]]"))
	}
}

func TestEveryTruncation(t *testing.T) {
	complete := []byte("[[2,0,1],[1000000,-1000000,-0],[[2,113],[-0,0],[1,1000000000000000]]]")
	for i := 0; i < len(complete); i++ {
		reject(t, complete[:i])
	}
	accept(t, complete, []int{2, 0, 1}, []int64{1000000, -1000000, 0}, [][2]int64{{2, 113}, {0, 0}, {1, 1000000000000000}})
}

func TestEveryPaddingByte(t *testing.T) {
	for b := 0; b < 256; b++ {
		// The first byte follows a comma. The last follows the document.
		// Neither can be silently discarded unless it is JSON whitespace.
		infix := append([]byte("[[0],"), byte(b))
		infix = append(infix, "[0],[]]"...)
		suffix := append([]byte("[[0],[0],[]]"), byte(b))
		for _, data := range [][]byte{infix, suffix} {
			switch byte(b) {
			case ' ', '\r', '\n', '\t':
				accept(t, data, []int{0}, []int64{0}, [][2]int64{})
			default:
				reject(t, data)
			}
		}
	}
}

func TestLongInvalidFields(t *testing.T) {
	huge := strings.Repeat("9", 65536)
	reject(t, []byte("[["+huge+"],[0],[]]"))
	reject(t, []byte("[[0],[-"+huge+"],[]]"))
	reject(t, []byte("[[0],[0],[["+huge+",0]]]"))
	reject(t, []byte("[[0],[0],[[0,1"+strings.Repeat("0", 65536)+"]]]"))
	reject(t, []byte("[[0],[0],[[0,-"+strings.Repeat("0", 65536)+"]]]"))
	reject(t, []byte("[[0,"+strings.Repeat(",", 200001)+"],[0],[]]"))
	reject(t, []byte("[[0],[0],[[0,0],"+strings.Repeat("[", 200001)+"]]"))
}

// All large fixtures are compact and have independently known contents.
func bulkInput(n, costs, pairs int) []byte {
	var b strings.Builder
	b.Grow(4*n + 6*pairs + 32)
	b.WriteString("[[")
	for i := 0; i < n; i++ {
		if i != 0 {
			b.WriteByte(',')
		}
		if n == 200000 && i == 0 {
			b.WriteString("199999")
		} else {
			b.WriteByte('0')
		}
	}
	b.WriteString("],[")
	for i := 0; i < costs; i++ {
		if i != 0 {
			b.WriteByte(',')
		}
		b.WriteByte('1')
	}
	b.WriteString("],[")
	for i := 0; i < pairs; i++ {
		if i != 0 {
			b.WriteByte(',')
		}
		if n == 200000 && i == pairs-1 {
			b.WriteString("[199999,1000000000000000]")
		} else {
			b.WriteString("[0,0]")
		}
	}
	b.WriteString("]]")
	return []byte(b.String())
}

func TestCounts(t *testing.T) {
	for _, n := range []int{199999, 200000} {
		states := make([]int, n)
		costs := make([]int64, n)
		requests := make([][2]int64, n)
		for i := range costs {
			costs[i] = 1
		}
		if n == 200000 {
			states[0] = 199999
			requests[n-1] = [2]int64{199999, 1_000_000_000_000_000}
		}
		accept(t, bulkInput(n, n, n), states, costs, requests)
	}
	reject(t, bulkInput(200001, 200001, 0))
	reject(t, bulkInput(200000, 199999, 0))
	reject(t, bulkInput(200000, 200001, 0))
	reject(t, bulkInput(1, 1, 200001))
}

func TestByteCapAndTinyOutputs(t *testing.T) {
	const size = 16 << 20
	raw := bytes.Repeat([]byte{' '}, size+1)
	const tiny = "[[0],[1],[]]"
	copy(raw, tiny)
	for _, n := range []int{size - 1, size} {
		x, y, q, ok := Read(raw[:n])
		if !ok || !slices.Equal(x, []int{0}) || !slices.Equal(y, []int64{1}) || q == nil || len(q) != 0 || cap(q) != 0 || cap(x) != 1 || cap(y) != 1 {
			t.Fatalf("bad padded singleton at %d", n)
		}
	}
	if x, y, q, ok := Read(raw); ok || x != nil || y != nil || q != nil {
		t.Fatal("oversized input accepted")
	}
	if string(raw[:len(tiny)]) != tiny || bytes.Count(raw, []byte{' '}) != len(raw)-len(tiny) {
		t.Fatal("padded input changed")
	}

	// Keep the same buffer, placing the padding between two query pairs.
	const prefix = "[[0,1],[2,-3],[[1,2],"
	const suffix = "[0,3]]]"
	copy(raw, prefix)
	copy(raw[size-len(suffix):size], suffix)
	x, y, q, ok := Read(raw[:size])
	if !ok || !slices.Equal(x, []int{0, 1}) || !slices.Equal(y, []int64{2, -3}) ||
		!slices.Equal(q, [][2]int64{{1, 2}, {0, 3}}) || cap(x) != 2 || cap(y) != 2 || cap(q) != 2 {
		t.Fatal("padding changed the shape of a two-state job")
	}
}

func TestSeparateResults(t *testing.T) {
	data := []byte("[[0],[1],[[0,1]]]")
	x, y, q, ok := Read(data)
	u, v, w, again := Read(data)
	if !ok || !again {
		t.Fatal("valid singleton rejected")
	}
	x[0], y[0], q[0][1] = 5, 7, 9
	if u[0] != 0 || v[0] != 1 || w[0][1] != 1 || string(data) != "[[0],[1],[[0,1]]]" {
		t.Fatal("returned storage overlaps another call or the input")
	}
}
