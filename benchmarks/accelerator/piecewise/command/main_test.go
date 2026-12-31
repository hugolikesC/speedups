package main

import (
	"bufio"
	"bytes"
	"encoding/json"
	"math/big"
	"os"
	"strings"
	"testing"
)

func TestExamples(t *testing.T) {
	tests := map[string]string{
		`[0,42]`:                                 "0",
		`[12,["if","<",0,1,-10,["*",2,"x"],25]]`: "140",
		`[1000000000000000,"x"]`:                 "499999999999999500000000000000",
		`[1000000000000000,["if","==",1,-1999999999999998,999999999999998000000000000001,-4,0]]`: "-4",
		`[5,["if","!=",1,-4,3,2,-3]]`:                              "0",
		`[5,["if",">",-1,0,4,3,8]]`:                                "30",
		`[20,["if","<=",0,-3,10,1,0]]`:                             "16",
		`[7,["*",["-","x",2],["+","x",3]]]`:                        "70",
		`[9,["if",">=",0,0,0,["*","x","x"],0]]`:                    "204",
		`[3,["if","==",0,0,1000000000000000000000000000000,0,-2]]`: "-6",
	}
	for in, want := range tests {
		got, err := solve(strings.NewReader(in))
		if err != nil || got.String() != want {
			t.Fatalf("input %s expected %s got %v %v", in, want, got, err)
		}
	}
}

func TestInvalid(t *testing.T) {
	cases := []string{
		"", "null", "[]", "[0]", "[1,2,3]", "[1,2] 2", "[1,2] {", "[1,2] trailing",
		`[false,2]`, `[1,1e2]`, `[1,1.0]`, `[-1,0]`, `[1000000000000001,0]`, `[1,1000001]`,
		`[0,["if","==",0,0,0,1,-1000001]]`, `[1,["if","<>",1,2,3,4,5]]`,
		`[1,["if",">",1000000000000000000000000000001,0,0,1,2]]`,
		`[1,{"x":1}]`, `[1,["*",true,1]]`, `[1,["+",1]]`, `[1,["if"]]`,
		`[2,["/",2,"x"]]`, `[1,"y"]`, `[0,["if","<",1,2,0,0,["*",1,[]]]]`,
		strings.Repeat(" ", maxBytes) + `[1,1]`,
	}
	nested := `"x"`
	for i := 0; i < 8; i++ {
		nested = `["*","x",` + nested + "]"
	}
	cases = append(cases, "[3,"+nested+"]")
	nested = "1"
	for i := 0; i < 24; i++ {
		nested = `["+",1,` + nested + "]"
	}
	cases = append(cases, "[0,"+nested+"]")
	nested = "1"
	for i := 0; i < 6; i++ {
		nested = `["+",` + nested + "," + nested + "]"
	}
	cases = append(cases, "[0,"+nested+"]")
	for i, in := range cases {
		if result, err := solve(strings.NewReader(in)); err == nil || result != nil {
			t.Fatalf("accepted invalid case %d", i)
		}
	}
}

func TestAllSigns(t *testing.T) {
	// Compare the segmented sum to evaluation at every index. This checks
	// clipping, repeated boundaries, negative leading terms and all ties.
	checks := 0
	for _, op := range []string{"<", "<=", "==", "!=", ">=", ">"} {
		for a := int64(-3); a <= 3; a++ {
			for b := int64(-9); b <= 9; b++ {
				for c := int64(-12); c <= 12; c++ {
					p := problem{length: 17, cuts: []int64{17}}
					q := &node{op: "if", test: op, a: big.NewInt(a), b: big.NewInt(b), c: big.NewInt(c),
						left: &node{op: "x", deg: 1}, right: &node{op: "int", c: big.NewInt(-9)}, deg: 1}
					p.boundaries(q.a, q.b, q.c)
					want := new(big.Int)
					for i := int64(0); i < p.length; i++ {
						want.Add(want, q.value(big.NewInt(i)))
					}
					if p.sum(q).Cmp(want) != 0 {
						t.Fatal(op, a, b, c)
					}
					checks++
				}
			}
		}
	}
	if checks != 19950 {
		t.Fatal(checks)
	}
}

func TestIndependent(t *testing.T) {
	path := os.Getenv("CURVE_CASES")
	if path == "" {
		t.Skip("use check.py for the independent reference")
	}
	f, err := os.Open(path)
	if err != nil {
		t.Fatal(err)
	}
	defer f.Close()
	lines := bufio.NewScanner(f)
	count := 0
	for lines.Scan() {
		var row struct {
			Problem json.RawMessage
			Answer  string
		}
		if err = json.Unmarshal(lines.Bytes(), &row); err != nil {
			t.Fatal(err)
		}
		got, err := solve(bytes.NewReader(row.Problem))
		if err != nil || got.String() != row.Answer {
			t.Fatalf("row %d expected %s got %v %v", count, row.Answer, got, err)
		}
		count++
	}
	if err = lines.Err(); err != nil {
		t.Fatal(err)
	}
	if count == 0 {
		t.Fatal("no cases")
	}
	t.Log("independent checks", count)
}
