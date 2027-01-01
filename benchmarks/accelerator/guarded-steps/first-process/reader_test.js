"use strict";
// Run with node reader_test.js [directory-of-py-files]. Only the trusted
// local implementation runs as JavaScript. Every rule is passed as text.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const implementation = path.join(__dirname, "reader.js");
const read = vm.runInThisContext(fs.readFileSync(implementation, "utf8") + "\nreadRules;",
                                 {filename: implementation});
const V = name => ["var", name];
const N = value => ["int", String(value)];
const X = V("x"), Y = V("y"), S = V("seed");
const initial = "def initial(seed):\n    return seed,\n";
const simple = "def step(x):\n    return x,\n";
const rule = body => initial + "def step(x):\n    " + body + "\n";
const rhs = text => read(rule("x = " + text + "\n    return (x,)")).step.body[0][2];
let errors = 0;
function reject(text) {
    assert.throws(() => read(text), e => e instanceof Error && /^Rule line \d+ /.test(e.message));
    ++errors;
}

const sample = [
    '"""Ignore the heading below.',
    'def initial(wrong):',
    '    return bad()',
    '"""',
    'def step_extra(arg):',
    '    ??? unsupported descriptive text',
    'def step(',
    '    x, # no action here )',
    '    y,',
    '):',
    '    x += y * 2',
    '    if not x < y and y or x == 0:',
    '        y //= 3',
    '    elif (x != -2):',
    '        if y:',
    '            y %= (x + 1)',
    '    else:',
    '        x -= y if y > 0 else -y',
    '    return (x), y',
    'def control(*args, **kwargs):',
    '    return import_anything()[0]',
    '    def step(fake):',
    '        return fake',
    '# def initial(bad):',
    'def initial(seed):',
    '    carry = 9_007_199_254_740_993 + (-seed)',
    '',
    '    return ((seed + 1 if seed else -seed, # )',
    '             carry,',
    '))',
    "other = '''",
    'def step(fake):',
    "'''"
].join("\r\n");
assert.deepEqual(read(sample), {
    initial: {params: ["seed"], body: [
        ["set", "carry", ["+", N("9007199254740993"), ["neg", S]]],
        ["return", [["if", S, ["+", S, N(1)], ["neg", S]], V("carry")]]
    ]},
    step: {params: ["x", "y"], body: [
        ["set", "x", ["+", X, ["*", Y, N(2)]]],
        ["if", ["or", ["and", ["not", ["<", X, Y]], Y], ["==", X, N(0)]],
            [["set", "y", ["//", Y, N(3)]]],
            [["if", ["!=", X, ["neg", N(2)]],
                [["if", Y, [["set", "y", ["%", Y, ["+", X, N(1)]]]], []]],
                [["set", "x", ["-", X, ["if", [">", Y, N(0)], Y, ["neg", Y]]]]]
            ]]
        ],
        ["return", [X, Y]]
    ]}
});

assert.deepEqual(rhs("-1 - 2 - 3 * 4 // 5 % 6"),
    ["-", ["-", ["neg", N(1)], N(2)], ["%", ["//", ["*", N(3), N(4)], N(5)], N(6)]]);
assert.deepEqual(rhs("1 if not not x else 2 if x >= 0 else 3"),
    ["if", ["not", ["not", X]], N(1), ["if", [">=", X, N(0)], N(2), N(3)]]);
assert.deepEqual(rhs("(x + 2) * -(x - 3)"), ["*", ["+", X, N(2)], ["neg", ["-", X, N(3)]]]);
assert.deepEqual(rhs("x or 1 // x if (x and 3) else 4"),
    ["if", ["and", X, N(3)], ["or", X, ["//", N(1), X]], N(4)]);
assert.deepEqual(rhs("7".repeat(256)), N("7".repeat(256)));
assert.deepEqual(rhs("_id1"), V("_id1"));
for (const op of ["<", "<=", "==", "!=", ">", ">="]) {
    assert.deepEqual(rhs("1 if x " + op + " 0 else 0"), ["if", [op, X, N(0)], N(1), N(0)]);
    reject(rule("if x " + op + " 1 < 2:\n        return x"));
}
for (const op of ["+", "-", "*", "//", "%"]) {
    const body = read(rule("x " + op + "= 2 + 3\n    return x")).step.body;
    assert.deepEqual(body, [["set", "x", [op, X, ["+", N(2), N(3)]]], ["return", [X]]]);
}
function many(count) {
    const names = Array.from({length: count}, (_, j) => "v" + j);
    return "def initial(seed):\n    return " + names.map(() => "seed").join(",") +
        "\ndef step(" + names.join(",") + ",):\n    return (" + names.join(",") + ",)";
}
assert.equal(read(many(16)).step.params.length, 16);
reject(many(17));

for (const entry of [
    null, 42, {}, "", initial, simple, initial + initial + simple, initial + simple + simple,
    " " + initial + simple, initial + " " + simple, "def initial(x):\n    return x\n" + simple,
    "def initial(seed):\n    return seed, 0\n" + simple,
    "def initial(seed):\n    return foo(seed)\n" + simple,
    initial + "def step(x, y):\n    return x",
    initial + "def step(x,x):\n    return x,x", initial + "def step():\n    return 0",
    initial + "def step(x=0):\n    return x", initial + "def step(1x):\n    return 0",
    initial + "def step(x): return x", initial + "def step(x):\n   return x",
    initial + "def step(x):\n\treturn x", initial + "def step(x):\n        return x",
    initial + "def step(x):\n    # empty", initial + "def step(x):\n    x = 1",
    initial + simple + "    x += foo(1)", " ".repeat(262145),
    initial + "def step(x):\n" + "    x = 0\n".repeat(11000) + "    return x"
]) reject(entry);
for (const keyword of ["if", "elif", "else", "and", "or", "not", "def", "class", "lambda",
                       "pass", "while", "return", "None", "True", "False", "import", "yield",
                       "async", "await", "for", "in", "as", "__debug__"]) {
    reject(initial + "def step(" + keyword + "):\n    return 0");
    reject(rule("x = " + keyword + "\n    return x"));
}
for (const text of [
    "x +", "x ** 2", "x / 3", "x == 1 != 2", "x + not x", "x or", "-not x",
    "x if x", "x if x if x else 1 else 0", "x..y", "x[0]", "x(1)", "(x, y)",
    "x; return 7", "x \\ ", "x # hidden\n    invalid", "f'hi'", "x$y", "π",
    "0.1", ".5", "1e3", "0x10", "1x", "012", "00", "1__2", "1_", "3".repeat(257),
    "x".repeat(129), "(".repeat(49) + "x" + ")".repeat(49), "x+".repeat(96) + "1",
    "-".repeat(100) + "1", "(x + 3", "3)", "", "x\t+ 1"
]) reject(rule("x = " + text + "\n    return x"));
for (const body of [
    "return", "return ()", "return x,,", "return x, y", "return (x,),", "return x: bad",
    "x, y = y, x\n    return x", "x = y = 1\n    return x", "else:\n        return x",
    "if x:\n    return x", "if x:\n            return x", "if x: return x",
    "if x:\n        return x\n    else x:\n        return x",
    "if x:\n        return x\n    else:\n        return x\n    elif x:\n        return x",
    "if x:\n        return x\n" + "    elif x:\n        return x\n".repeat(32)
]) reject(rule(body));
const outside = "throw new Error('must not run')\n";
assert.deepEqual(read(outside + simple + initial + outside), read(initial + simple));
reject(rule("return (() => process.exit(5))()"));
console.log("Reader examples passed, including", errors, "rejections");
if (process.argv[2]) {
    const folder = process.argv[2];
    const files = fs.readdirSync(folder).filter(f => f.endsWith(".py"));
    assert.ok(files.length);
    for (const file of files) {
        const result = read(fs.readFileSync(path.join(folder, file), "utf8"));
        assert.deepEqual(result.initial.params, ["seed"]);
        for (const fn of [result.initial, result.step]) {
            const last = fn.body[fn.body.length - 1];
            assert.equal(last[0], "return", file);
            assert.equal(last[1].length, result.step.params.length, file);
        }
    }
    console.log("Checked", files.length, "programs as plain text");
}
