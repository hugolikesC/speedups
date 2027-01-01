"use strict";
// Only the fixed files below are trusted as JavaScript. Rule text is data.
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const assert = require("node:assert/strict");
const files = ["reader.js", "engine.js"];
const compiler = files.map(file=>fs.readFileSync(path.join(__dirname,file),"utf8")).join("\n");
const [compile, solve] = vm.runInThisContext(
    "(function(){\n'use strict';\n" + compiler + "\nreturn [s=>compileRules(readRules(s)),solveRuleFile];})()");
const lo = -(1n<<63n), hi = -lo-1n;
const ints = [lo, lo+1n, -4294967296n, -3037000500n, -3037000499n, -77n, -64n,
              -3n, -2n, -1n, 0n, 1n, 2n, 3n, 63n, 64n, 3037000499n, 3037000500n,
              4294967296n, hi-1n, hi];
const unary = body => "def initial(seed):\n    return seed,\ndef step(x):\n    " +
                      body.replaceAll("\n", "\n    ") + "\n";
let checked = 0, refused = 0;
const floor = (a,b) => a/b - ((a<0n)!==(b<0n) && a%b!==0n ? 1n : 0n);
const ops = new Map([["+",(a,b)=>a+b],["-",(a,b)=>a-b],["*",(a,b)=>a*b],
                     ["//",floor],["%",(a,b)=>a-b*floor(a,b)]]);
function compare(run,x,want) {
    if (want === null || want < lo || want > hi) {
        assert.throws(()=>run(x,1n),WebAssembly.RuntimeError);
        ++refused;
    } else {
        assert.deepEqual(run(x,1n),[want]);
        ++checked;
    }
}
for (const [op, f] of ops) {
    for (const y of ints) {
        // Test constant propagation, unknown divisors and both operand orders.
        for (const flip of [false,true]) {
            const left = flip ? "y" : "x", right = flip ? "x" : "y";
            const body = "\nreturn " + left + " " + op + " " + right + ",";
            const a = compile(unary("y = " + y + body));
            const b = compile(unary("y = " + y + " if x == x else x" + body));
            for (const x of ints) {
                const args = flip ? [y,x] : [x,y];
                const want = args[1]===0n && ["//","%"].includes(op) ? null : f(...args);
                compare(a,x,want);
                compare(b,x,want);
            }
        }
    }
}
for (const x of ints) {
    compare(compile(unary("return -x,")), x, -x);
    compare(compile(unary("return x + (x // 2 - x // 3) * (x % 7),")),x,x+(floor(x,2n)-floor(x,3n))*(x-7n*floor(x,7n)));
}
const permutation = [
    "def initial(seed):",
    "    return seed, 2, 3, 4",
    "def step(a, b, c, d):",
    "    if a > 0:",
    "        t = b",
    "    elif a < 0:",
    "        t = a // 2",
    "    else:",
    "        t = d",
    "    return t, c, d, a",
].join("\n");
const move = compile(permutation);
for (const seed of ints) {
    let a = seed, b = 2n, c = 3n, d = 4n;
    for (let i=0n; i<30n; i++) {
        assert.deepEqual(move(seed,i),[a,b,c,d]);
        [a,b,c,d] = [a>0n ? b : a<0n ? floor(a,2n) : d,c,d,a];
        ++checked;
    }
}
const lazy = unary("if x == 0 or x > 0 and 5 // x >= 0:\n    x += 1\n" +
                   "else:\n    x = -x if x != 0 else 1 % 0\nreturn x,");
assert.equal(solve(lazy,"0","3"),"(3,)");
assert.equal(solve(lazy,"-100","1"),"(100,)");
assert.equal(solve(lazy,String(lo),"0"),"(-9223372036854775808,)");
assert.equal(solve(unary("return 1 if not x else 0,"),"1","7"),"(0,)");
assert.equal(solve(unary("__proto__ = x\nconstructor = __proto__ + 1\nreturn constructor,"),"8","1"),"(9,)");
assert.throws(()=>move(0,1n));
assert.throws(()=>move(hi+1n,1n));
assert.throws(()=>move(0n,-1n));
assert.throws(()=>move(0n,100000001n));
for (const s of ["", "-1", "0x100", "+10", "3.5", "99 ", "1\n", "01", "100000001"]) {
    assert.throws(()=>solve(lazy,"0",s));
}
for (const code of ["if x:\n    y = 1\nreturn y,", "y += 1\nreturn y,",
        "return x,\nx = 3", "if x:\n    return 1,\nreturn 2,",
        "return x == x,", "return x and 1,", "b = not x\nreturn x,",
        "return 9223372036854775808,", "return -9223372036854775809,",
        Array.from({length:256},(_,i)=>"a"+i+" = x").join("\n")+"\nreturn x,"]) {
    assert.throws(()=>compile(unary(code)));
}
for (const bad of ["(x + 1) - 1", "(x * 2) % 5", "0 * (x + 1)", "1 // (x - x)"]) {
    assert.throws(()=>solve(unary("return " + bad + ","),String(hi),"1"),WebAssembly.RuntimeError);
}
const wide = compile(unary("x += x\n".repeat(300) + "return x,"));
assert.deepEqual(wide(0n,1n),[0n]);
assert.throws(()=>wide(0n,100000000n),/step size/);
console.log(checked,"exact calculations,",refused,"expected arithmetic traps, plus syntax and bounds checks.");
