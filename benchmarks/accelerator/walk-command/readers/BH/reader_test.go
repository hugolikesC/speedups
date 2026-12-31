package parser

import (
	"bytes"
	"encoding/json"
	"math/rand"
	"slices"
	"strings"
	"testing"
)

func checkDocument(t *testing.T, raw []byte, successors []int, costs []int64, queries [][2]int64) {
	t.Helper()
	before := bytes.Clone(raw)
	n, c, q, ok := Read(raw)
	if !bytes.Equal(raw, before) {
		t.Fatal("input changed while reading a valid document")
	}
	if !ok || n == nil || c == nil || q == nil || !slices.Equal(n, successors) ||
		!slices.Equal(c, costs) || !slices.Equal(q, queries) {
		t.Fatalf("unexpected reply for %d bytes, expected lengths %d and %d, got %d, %d, %d and %v",
			len(raw), len(successors), len(queries), len(n), len(c), len(q), ok)
	}
}

func rejectDocument(t *testing.T, raw []byte) {
	t.Helper()
	before := bytes.Clone(raw)
	n, c, q, ok := Read(raw)
	if !bytes.Equal(raw, before) {
		t.Fatal("input changed while rejecting a malformed document")
	}
	if ok || n != nil || c != nil || q != nil {
		t.Fatalf("malformed input of %d bytes returned data or success, prefix %q", len(raw), raw[:min(96, len(raw))])
	}
}

func serialized(t *testing.T, n []int, c []int64, q [][2]int64) []byte {
	t.Helper()
	data, err := json.Marshal([3]any{n, c, q})
	if err != nil {
		t.Fatal(err)
	}
	return data
}

func TestKnownRecords(t *testing.T) {
	checkDocument(t, []byte("[[0],[0],[]]"), []int{0}, []int64{0}, [][2]int64{})
	checkDocument(t, []byte("[[-0],[-0],[[-0,-0]]]"), []int{0}, []int64{0}, [][2]int64{{0, 0}})
	checkDocument(t, []byte("[[1,0],[10,-2],[[0,8],[1,0]]]"), []int{1, 0}, []int64{10, -2}, [][2]int64{{0, 8}, {1, 0}})
	raw := []byte(" \n\r\t[ [ 2 , -0,1 ] ,\r[ -1000000 , 1000000, -0 ] ,\n" +
		" [ [ -0 , 1000000000000000 ] , [ 2,\t999999999999999 ] , [1, -0] ] ] \t\r\n")
	checkDocument(t, raw, []int{2, 0, 1}, []int64{-1000000, 1000000, 0},
		[][2]int64{{0, 1000000000000000}, {2, 999999999999999}, {1, 0}})
	var q [][2]int64
	for power := int64(1); power <= 1000000000000000; power *= 10 {
		for _, v := range []int64{power - 1, power, power + 1} {
			if v <= 1000000000000000 {
				q = append(q, [2]int64{0, v})
			}
		}
	}
	n, c := []int{0}, []int64{-1}
	checkDocument(t, serialized(t, n, c, q), n, c, q)
}

func TestGeneratedDocuments(t *testing.T) {
	r := rand.New(rand.NewSource(782341))
	for trial := 0; trial < 640; trial++ {
		count := 1 + r.Intn(53)
		n, c := make([]int, count), make([]int64, count)
		for j := range n {
			n[j] = r.Intn(count)
			c[j] = int64(r.Intn(2000001) - 1000000)
			if j%4 == 0 {
				c[j] = int64(r.Intn(199) - 99)
			}
		}
		q := make([][2]int64, trial%26)
		for j := range q {
			v := r.Int63n(1000000000000001)
			switch j % 4 {
			case 0:
				v = int64(r.Intn(100))
			case 1:
				v = r.Int63n(100000000)
			}
			q[j] = [2]int64{int64(r.Intn(count)), v}
		}
		raw := serialized(t, n, c, q)
		if trial%2 != 0 {
			spaced := make([]byte, 0, len(raw)*2)
			for _, ch := range raw {
				if ch == '[' || ch == ']' || ch == ',' {
					spaced = append(spaced, " \n\r\t"[r.Intn(4)], ch, " \n\r\t"[r.Intn(4)])
				} else {
					spaced = append(spaced, ch)
				}
			}
			raw = spaced
		}
		checkDocument(t, raw, n, c, q)
	}
}

func TestBadShapesAndBounds(t *testing.T) {
	invalid := []string{
		"", "null", "[]", "{}", "true", "[[],[],[]]", "[[ ],[0],[]]",
		"[[0],[0]]", "[[0],[0],[],[]]", "[[0],[0],[],,]", "[[0],[0],[],]",
		"[[0],[0],null]", "[0,[0],[]]", "[[0],0,[]]", "[[0],[0],0]",
		"[[[0]],[0],[]]", "[[0],[[0]],[]]", "[[0],[0],[[[0,0]]]]",
		"[[0],[0],[0,0]]", "[[0],[0],[[]]]", "[[0],[0],[[0]]]",
		"[[0],[0],[[0,0,0]]]", "[[0],[0],[[0,]]]", "[[0],[0],[[,0]]]",
		"[[0],[0],[[0,0],]]", "[[0],[0],[[0,0,]]]", "[[0],[0],[[0,0][0,0]]]",
		"[[0],[0],[[0,0],,[0,0]]]", "[[0],[0],[[0 0]]]", "[[0,],[0],[]]",
		"[[,0],[0],[]]", "[[0],[0,],[]]", "[[0][0],[]]", "[[0],,[0],[]]",
		"[[0],[0][]]", "[[0,0],[0],[]]", "[[0],[0,1],[]]", "[[0],[],[]]",
		"[[1],[0],[]]", "[[-1],[0],[]]", "[[2,1],[0,0],[]]",
		"[[0],[-1000001],[]]", "[[0],[1000001],[]]", "[[0],[12345678],[]]",
		"[[0],[0],[[1,0]]]", "[[0],[0],[[-1,0]]]", "[[0],[0],[[0,-1]]]",
		"[[0],[0],[[0,1000000000000001]]]", "[[0],[0],[[0,10000000000000000]]]",
		"[[0],[0],[]]0", "[[0],[0],[]]\x00", "[[0],[0],[]] []", "[[0],[0],[]]//note",
		"[[0],/*a*/[0],[]]", "[[0],[0],[]]\v", "\f[[0],[0],[]]", "[[0],\u00a0[0],[]]",
		"\ufeff[[0],[0],[]]", "[[0],[0],[]]\xff", "[[0],\x00[0],[]]",
	}
	for _, raw := range invalid {
		rejectDocument(t, []byte(raw))
	}
	for _, token := range []string{"+0", "-", "- 0", "--0", "00", "-00", "00001", "01", "-01", "0.0",
		".1", "1e0", "0E-1", "1_0", "0x0", "\"0\"", "null", "[]", "false", "9223372036854775808",
		"-9223372036854775809", "18446744073709551616", "-18446744073709551616"} {
		rejectDocument(t, []byte("[["+token+"],[0],[]]"))
		rejectDocument(t, []byte("[[0],["+token+"],[]]"))
		rejectDocument(t, []byte("[[0],[0],[["+token+",0]]]"))
		rejectDocument(t, []byte("[[0],[0],[[0,"+token+"]]]"))
	}
}

func TestTruncationsAndDigitBytes(t *testing.T) {
	raw := []byte("[[1,0],[-1000000,119990],[[1,1000000000000000],[0,-0]]]")
	for i := 0; i < len(raw); i++ {
		rejectDocument(t, raw[:i:i])
	}
	for _, field := range []struct{ pre, digits, post string }{
		{"[[0],[", "123456", "],[]]"},
		{"[[0],[0],[[0,", "123456789012345", "]]]"},
	} {
		b := []byte(field.pre + field.digits + field.post)
		for j := 1; j < len(field.digits)-1; j++ {
			pos := len(field.pre) + j
			for v := 0; v < 256; v++ {
				if v >= '0' && v <= '9' {
					continue
				}
				b[pos] = byte(v)
				rejectDocument(t, b)
			}
			b[pos] = field.digits[j]
		}
	}
}

func TestLimits(t *testing.T) {
	const count = 200000
	n, c, q := make([]int, count), make([]int64, count), make([][2]int64, count)
	for i := range n {
		n[i] = count - i - 1
		c[i] = [...]int64{-1000000, 0, 1000000, 999999}[i%4]
		q[i] = [2]int64{int64(i), 1000000000000000 - int64(i)}
	}
	checkDocument(t, serialized(t, n[1:], c[1:], q[:count-1]), n[1:], c[1:], q[:count-1])
	checkDocument(t, serialized(t, n, c, q), n, c, q)
	list := strings.Repeat("0,", count) + "0"
	rejectDocument(t, []byte("[["+list+"],["+list+"],[]]"))
	rejectDocument(t, []byte("[[0],[0],["+strings.Repeat("[0,0],", count)+"[0,0]]]"))
	rejectDocument(t, []byte("[[0],[0],["+strings.Repeat("[", count)+"]]"))
}

func TestByteLimitAndLongNumbers(t *testing.T) {
	const limit = 16 << 20
	raw := bytes.Repeat([]byte{' '}, limit+1)
	copy(raw, "[[0],[0],[]]")
	for _, size := range []int{limit - 1, limit} {
		checkDocument(t, raw[:size:size], []int{0}, []int64{0}, [][2]int64{})
	}
	rejectDocument(t, raw)
	huge := strings.Repeat("0", 1<<20)
	rejectDocument(t, []byte("[[0],[0],[[0,1"+huge+"]]]"))
	rejectDocument(t, []byte("[[0],[-0"+huge+"],[]]"))
	rejectDocument(t, []byte("[[0"+huge+"],[0],[]]"))
	rejectDocument(t, []byte("[[0],[0],[[-0"+huge+",0]]]"))
}

func TestRetainedSlices(t *testing.T) {
	data := []byte("[[0],[-123456],[[0,123456789012345]]]")
	n, c, q, ok := Read(data)
	if !ok {
		t.Fatal("valid input rejected")
	}
	savedN, savedC, savedQ, ok := Read(data)
	if !ok {
		t.Fatal("repeat rejected")
	}
	n[0], c[0], q[0][1] = 1, 2, 3
	if savedN[0] != 0 || savedC[0] != -123456 || savedQ[0][1] != 123456789012345 {
		t.Fatal("result storage shared between calls")
	}
}
