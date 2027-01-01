package curve

import (
	"bytes"
	"encoding/json"
	"math/big"
	"math/rand"
	"strconv"
	"testing"
)

func compare(t *testing.T, b []byte) {
	t.Helper()
	p, tree, err := decodeGeneral(b)
	got, e := Sum(b)
	if err != nil || len(b) > MaxBytes {
		if e == nil || got != nil {
			t.Fatalf("accepted invalid input %.150s", b)
		}
		return
	}
	want := p.sum(tree)
	if e != nil || got == nil || got.Cmp(want) != 0 {
		t.Fatalf("input %.200s expected %v got %v %v", b, want, got, e)
	}
}

func TestInput(t *testing.T) {
	for _, s := range []string{
		"", "[]", "false", "null", "[0,0] 3", "[0,0] x", "[0,true]", "[0,1,2]", "[1.0,0]",
		"[10,1.5]", "[2,01]", "[3,+1]", "[4,-01]", "[5,1e3]", "[1,[]]", "[1,null]", "[0,[1,2,3]]",
		"[1,1000001]", "[-1,1]", "[1000000000000001,0]", "[0,{}]", "[1,1\u000b]", "[1,0\u0000]",
		`[1,["+",1]]`, `[0,["+",1,2,3]]`, `[1,["if","!",0,0,0,1,2]]`,
		`[2,["if","<",0,0,0,-999999,1000001]]`, `[0,["if","==",0,0,0,9,true]]`,
		`[1,["if","<",-1000000000000000000000000000001,0,1,2,3]]`,
		`[2,["if","<",-1000000000000000000000000000000,0,0,-1000000,1]]`,
		`[1000000000000000,["if","==",1,-1999999999999998,999999999999998000000000000001,-4,0]]`,
		`[2,"\u0078"]`, `[3,["\u002b","x",1]]`, `[3,["if","\u003c",1,-1,0,1,2]]`,
		"[ -0, -0 ]", " \n[ 10,\t[ \"+\", 3, \"x\" ] ]\r\n",
	} {
		compare(t, []byte(s))
	}
	input := []byte(`[4,["-",0,["*","x","x"]]]`)
	input = append(input, bytes.Repeat([]byte(" "), MaxBytes-len(input))...)
	compare(t, input)
	compare(t, append(input, ' '))
	var terms func(int) string
	terms = func(n int) string {
		if n == 1 {
			return "5"
		}
		return `["+",` + terms(n/2) + "," + terms(n-n/2) + "]"
	}
	for _, n := range []int{47, 48, 49} {
		compare(t, []byte("[1000,"+terms(n)+"]"))
	}
	a := "\"x\""
	for i := 1; i <= 24; i++ {
		a = `["-",` + a + ",1]"
		compare(t, []byte("[5,"+a+"]"))
	}
	a = "\"x\""
	for i := 1; i <= 9; i++ {
		a = `["*",` + a + `,"x"]`
		compare(t, []byte("[5,"+a+"]"))
	}
}

func TestThresholds(t *testing.T) {
	tests := []string{"<", "<=", "==", "!=", ">=", ">"}
	for _, op := range tests {
		for a := -4; a <= 4; a++ {
			for b := -11; b <= 11; b++ {
				for c := -15; c <= 15; c++ {
					data, _ := json.Marshal([]any{17, []any{"if", op, a, b, c, []any{"*", "x", "x"}, -17}})
					compare(t, data)
				}
			}
		}
	}
}

func TestSquareEdges(t *testing.T) {
	r := rand.New(rand.NewSource(980301))
	for i := 0; i < 2200; i++ {
		pivot := int64(r.Intn(520000000) + 1)
		delta := int64(i%7) - 3
		a := int64(1)
		if i%2 == 1 {
			a = -1
		}
		test := []string{"<", ">", "<=", ">="}[(i/2)%4]
		e := []any{"if", test, a, -2 * a * pivot, a*pivot*pivot + delta, []any{"+", "x", 5}, -13}
		data, _ := json.Marshal([]any{int64(1000000000000000), e})
		compare(t, data)
	}
}

func TestPrefixes(t *testing.T) {
	for degree := 0; degree <= 8; degree++ {
		var e any = 1
		for i := 0; i < degree; i++ {
			e = []any{"*", e, "x"}
		}
		for n := 0; n <= 10; n++ {
			data, _ := json.Marshal([]any{n, e})
			sum, err := Sum(data)
			if err != nil {
				t.Fatal(err)
			}
			want := new(big.Int)
			for i := 0; i < n; i++ {
				want.Add(want, new(big.Int).Exp(big.NewInt(int64(i)), big.NewInt(int64(degree)), nil))
			}
			if sum.Cmp(want) != 0 {
				t.Fatal(degree, n, sum, want)
			}
			compare(t, data)
		}
	}
}

func TestMutations(t *testing.T) {
	data := []byte(`[29,["if",">=",-1,22,-100,["*","x",3],["-",4,"x"]]]`)
	for i := range data {
		compare(t, data[:i])
		for _, b := range []byte("[]012.+-\" e\t\n,xa!\\") {
			changed := bytes.Clone(data)
			changed[i] = b
			compare(t, changed)
		}
	}
	for i := 17; i <= 33; i++ {
		v := bytes.Repeat([]byte{'9'}, i)
		compare(t, []byte(`[1,["if",">",`+string(v)+",0,1,2,3]]"))
	}
	for i := 0; i < 100; i++ {
		compare(t, []byte("["+strconv.Itoa(i)+",0]"))
	}
}
