package schema

import (
	"bytes"
	"encoding/json"
	"reflect"
	"strings"
	"testing"
)

func must(t *testing.T, s string) Query {
	t.Helper()
	q, err := Parse(s)
	if err != nil {
		t.Fatal(s, err)
	}
	return q
}

func TestParse(t *testing.T) {
	q := must(t, " sum( (x[0] - -3) * x[1] + y[3] - 2 for x in A for y in B if y[2] > x[1] for z in C ) ")
	if !reflect.DeepEqual(q.Names, []string{"A", "B", "C"}) ||
		!reflect.DeepEqual(q.Edges, []Edge{{0, 1, "<", 2}, {0, 0, "*", 0}}) {
		t.Fatal(q)
	}
	e := q.Formula
	if e.Op != "-" || e.R.Value != 2 || e.L.Op != "+" || e.L.R.Table != 1 || e.L.R.Field != 3 || e.L.L.Op != "*" || e.L.L.L.R.Value != -3 {
		t.Fatal("tree shape")
	}
	for a, b := range map[string]string{"<": ">", "<=": ">=", ">": "<", ">=": "<=", "==": "==", "!=": "!="} {
		f := must(t, "sum(0 for a in A for b in B for c in C if c[3]"+a+"b[2])")
		g := must(t, "sum(0 for a in A for b in B for c in C if b[2]"+b+"c[3])")
		if !reflect.DeepEqual(f, g) || f.Edges[1] != (Edge{1, 2, b, 3}) {
			t.Fatal(a, b)
		}
	}
	must(t, "sum(-1000000 + 1000000 for data1 in A_2)")
	must(t, "sum(1"+strings.Repeat("+1", 31)+" for a in A)")
	must(t, "sum(1 for x in X for a in A for b in B for c in C for d in D for e in E for f in F for g in G)")
}

func TestReject(t *testing.T) {
	for _, s := range []string{
		"", "  ", "sum(1)", "sum(x[0] for x in users if x[0] > x[2])",
		"sum(x[1] for x in a for x in b)", "sum(x[1] for x in a for y in a)",
		"sum(y[0] for x in A)", "sum(1 for sum in A)", "sum(1 for x in sum)",
		"sum(1 for a in A for b in B if a[0]==a[1])", "sum(1 for a in A for b in B if b[0]==b[1])",
		"sum(1 for a in A for b in B if b[0] = a[0])", "sum(1 for a in A for b in B if b[0] != a[0] != b[0])",
		"sum(1 for a in A for b in B if b[0] < c[0] for c in C)",
		"sum(1 for a in A for b in range(4))", "sum(1 for a in A if 1)", "sum(1 for x in None)",
		"sum(1 for a in A for b in B for c in C for d in D for e in E for f in F for g in G for h in H for i in I)",
		"sum(1 for x in A)#", "sum(1 for x in A)\n", "sum(1 for a in A) + 1",
		"sum(1 for a in A)" + strings.Repeat(" ", 1024),
	} {
		if _, err := Parse(s); err == nil {
			t.Fatal("accepted", s)
		}
	}
	for _, f := range []string{"", "True", "-x[0]", "x[-1]", "x[4]", "x[1][3]", "x(1)", "-(-1)", "1000001",
		"000", "1_000", "０", "0.0", "2**4", "1//2", "0x3", "x[3].value", "(1+2", "1-", "1" + strings.Repeat("+1", 32),
		strings.Repeat("(1+2)*", 7) + "1", strings.Repeat("(", 65) + "1" + strings.Repeat(")", 65)} {
		if _, err := Parse("sum(" + f + " for x in A)"); err == nil {
			t.Fatal(f)
		}
	}
}

func TestRead(t *testing.T) {
	q := must(t, "sum(x[0] for x in A for y in B)")
	r, err := q.Read(strings.NewReader(" { \"B\": [ ], \"\\u0041\": [[ -0,1000000, -1000000,5 ]]}\t\n"))
	if err != nil || len(r[1]) != 0 || r[0][0] != (Row{0, 1000000, -1000000, 5}) {
		t.Fatal(r, err)
	}
	for _, bad := range []string{"", "{}", "[]", "null", "{\"A\":[]}", "{\"B\":[],\"B\":[]}", "{\"A\":[],\"B\":[],\"C\":[]}", "{\"A\":[],\"B\":[],}", "{\"A\":[],\"B\":[]}0", "{\"A\":[],\"\\u0041\":[]}"} {
		if _, e := q.Read(strings.NewReader(bad)); e == nil {
			t.Fatal("accepted", bad)
		}
	}
	q = must(t, "sum(a[0] for a in A)")
	for _, bad := range []string{"null", "1", "[null]", "[[]]", "[[1,2,3]]", "[[1,2,3,4,5]]", "[[1,2,3,4],]", "[[1,2,3,,4]]",
		"[[1,2,3,  - 1]]", "[[0,0,0,1.0]]", "[[0,0,0,1e2]]", "[[0,0,0,true]]", "[[0,0,0,01]]", "[[1000001,1,1,1]]", "[[-1000001,1,1,1]]"} {
		if _, e := q.Read(strings.NewReader("{\"A\":" + bad + "}")); e == nil {
			t.Fatal("accepted", bad)
		}
	}
	for _, n := range []int{MaxRows, MaxRows + 1} {
		table := "{\"A\":[" + strings.Repeat("[1,2,3,4],", n-1) + "[1,2,3,4]]}"
		v, err := q.Read(strings.NewReader(table))
		if n == MaxRows && (err != nil || len(v[0]) != n) || n > MaxRows && err == nil {
			t.Fatal(n, err)
		}
	}
	if _, e := q.Read(strings.NewReader("{\"A\":[]}" + strings.Repeat(" ", MaxBytes))); e == nil {
		t.Fatal("large")
	}
}

func FuzzTables(f *testing.F) {
	f.Add([]byte("{\"A\":[[1,2,3,4]]}"))
	f.Add([]byte("{\"A\":[]}"))
	q := Query{Names: []string{"A"}}
	f.Fuzz(func(t *testing.T, data []byte) {
		if len(data) > 16384 {
			return
		}
		if got, e := q.Read(bytes.NewReader(data)); e == nil {
			var object map[string][][]int64
			if err := json.Unmarshal(data, &object); err != nil || len(object) != 1 || len(object["A"]) != len(got[0]) {
				t.Fatal("JSON disagreement")
			}
			for i, row := range object["A"] {
				if !reflect.DeepEqual(row, got[0][i][:]) {
					t.Fatal("row mismatch")
				}
			}
		}
	})
}
