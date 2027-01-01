package main

import (
	"bytes"
	"strings"
	"testing"
)

const kitCase = `["grid","",[8,8,[[1,1,7]],[0,0,0,0,1,0,0,0,0,0]]]`
const aheadCase = `["paired","",[1000000000000000,[1,0,2],">",[1,-1,2],[1,0,0,0,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0,0]]]`

func TestRegions(t *testing.T) {
	data := strings.Join([]string{one, kitCase, aheadCase, two, three, four, curveCase, roundedCase,
		strings.Replace(aheadCase, `">"`, `"\u003e"`, 1),
		strings.Replace(kitCase, "grid", `g\u0072id`, 1),
	}, "\n")
	var out bytes.Buffer
	if err := run(strings.NewReader(data), &out); err != nil || out.String() != answer+"126\n500000000000000\n[15,40]\n64\n30\n140\n188\n500000000000000\n126\n" {
		t.Fatal(err, out.String())
	}
	for _, bad := range []string{
		strings.Replace(kitCase, `""`, `"x"`, 1),
		strings.Replace(aheadCase, `""`, `"x"`, 1),
		strings.Replace(aheadCase, `">"`, `"="`, 1),
		strings.Replace(aheadCase, `">"`, `"> "`, 1),
		strings.Replace(aheadCase, "[1,0,2]", "[1,0,0]", 1),
		strings.Replace(aheadCase, "[1,-1,2]", "[1,-1,-2]", 1),
		strings.Replace(aheadCase, "[1,-1,2]", "[1,-1,2,3]", 1),
		strings.Replace(aheadCase, "1000000000000000", "1000000000000001", 1),
		strings.Replace(aheadCase, "1000000000000000", "1e4", 1),
		strings.Replace(kitCase, "8,8", "-1,8", 1),
		strings.Replace(kitCase, "8,8", "null,8", 1),
		strings.Replace(kitCase, "8,8", "true,8", 1),
		strings.Replace(kitCase, "8,8", "8.0,8", 1),
		strings.Replace(kitCase, "8,8", "08,8", 1),
		strings.Replace(kitCase, "[1,1,7]", "[1,1,7,0]", 1),
		strings.Replace(kitCase, "[1,1,7]", "[1,1,1000000000000000000000000000001]", 1),
		strings.Replace(kitCase, "[1,1,7]", strings.Repeat("[1,1,7],", 48)+"[1,1,7]", 1),
		strings.Replace(kitCase, "[0,0,0", "[0,0", 1),
		strings.Replace(kitCase, "[0,0,0", "[0,0,0,0", 1),
		strings.Replace(kitCase, "[0,0,0", "[0,0,-1000001", 1),
		strings.Replace(kitCase, "[[1,1,7]]", "null", 1),
		strings.Replace(kitCase, "[1,1,7]", "[1,1,null]", 1),
		kitCase + "[]",
	} {
		out.Reset()
		if err := run(strings.NewReader(one+"\n"+kitCase+"\n"+bad), &out); err == nil || out.Len() != 0 {
			t.Fatal("partial or accepted", bad, out.String())
		}
	}
}
