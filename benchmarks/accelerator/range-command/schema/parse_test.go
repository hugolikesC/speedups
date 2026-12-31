package schema_test

import (
	"reflect"
	"speedups.local/ranges/schema"
	"strings"
	"testing"
)

func TestShape(t *testing.T) {
	params := map[string]int64{"n": 1000000000000000, "c": -9}
	b, e, err := schema.Parse("sum( (i - j+1)*c for i in range(n) for j in range(1+2*i) )", params)
	want := [][]int64{{1000000000000000}, {1, 2}}
	if err != nil || !reflect.DeepEqual(b, want) {
		t.Fatal(b, err)
	}
	if e.Op != "*" || e.R.Value != -9 || e.L.Op != "+" || e.L.L.Op != "-" || e.L.L.L.Index != 0 || e.L.L.R.Index != 1 || e.L.R.Value != 1 {
		t.Fatal("formula")
	}
	b, _, err = schema.Parse("sum(k*3 - 2*(j-i) for i in range(0) for j in range(i+1) for k in range(2*(i+j)+1))", nil)
	if err != nil || !reflect.DeepEqual(b, [][]int64{{0}, {1, 1}, {1, 2, 2}}) {
		t.Fatal(b, err)
	}
	_, _, err = schema.Parse("sum(0 for before in range(3) for final in range(before) for spare in range(2))", nil)
	if err != nil {
		t.Fatal(err)
	}
}

func TestLimits(t *testing.T) {
	for _, s := range []string{
		"", "sum(1)", "sum(i) for i in range(1)", "sum(1 for i in range(2) for i in range(0))",
		"sum(i for i in range(i))", "sum(1 for i in range(j) for j in range(2))",
		"sum(i for i in range(3) if i)", "sum(i for i in range(-1))", "sum(1 for x in range(1000000000000001))",
		"sum(1 for x in range(1000000000000000+1))", "sum(x for x in range(1) for j in range(9*x))",
		"sum(x for x in range(1) for j in range(8*x+x))", "sum(x for x in range(1) for j in range(x*x))",
		"sum(1 for sum in range(1))", "sum(1 for i in range(2,3))", "sum(1 for i in range(02))",
		"sum(-i for i in range(3))", "sum(3.0 for i in range(2))", "sum(x[0] for x in range(3))",
		"sum(abs(x) for x in range(2))", "sum((() for x in range(1))", "sum(1 for x in range(2)) + 1",
		"sum(1 for i in range(2) for j in range(3) for k in range(2) for l in range(1) for m in range(0) for o in range(2))",
		"sum(" + strings.Repeat("x*", 9) + "x for x in range(2))",
		"sum(" + strings.Repeat("x+", 24) + "x for x in range(2))",
		"sum(1 for x in range(1))" + strings.Repeat(" ", 1024),
	} {
		if _, _, e := schema.Parse(s, nil); e == nil {
			t.Fatal("accepted", s)
		}
	}
	for _, p := range []map[string]int64{{"n": -1}, {"n": 2, "m": 4}, {"n": 7, "x": 1}, {"n": 1000000000000001}} {
		if _, _, e := schema.Parse("sum(x for x in range(n))", p); e == nil {
			t.Fatal(p)
		}
	}
	if _, _, e := schema.Parse("sum(n for x in range(3))", map[string]int64{"n": 1000001}); e == nil {
		t.Fatal("large constant")
	}
}

func TestInput(t *testing.T) {
	for _, s := range []string{"", "[]", "null", "{\"a\":1,\"a\":2}", "{\"x\":null}", "{\"x\":true}", "{\"x\":1.3}", "{\"x\":1e1}", "{\"range\":0}", "{\"x\":-1000001}", "{\"x\":1000000000000001}", "{\"y\":2}[]", "{}" + strings.Repeat(" ", 65536)} {
		if _, err := schema.Read(strings.NewReader(s)); err == nil {
			t.Fatal(s)
		}
	}
	data, err := schema.Read(strings.NewReader("{\"n\":1000000000000000,\"k\":-1000000}"))
	if err != nil || data["n"] != 1000000000000000 || data["k"] != -1000000 {
		t.Fatal(data, err)
	}
}
