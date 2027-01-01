// Assemble a private WebAssembly arithmetic function. There are no imports,
// tables, linear memory or data segments. Rule text is never JS source.
function compileRules(rules) {
    "use strict";
    const LOW = -(1n << 63n), HIGH = (1n << 63n) - 1n;
    const full = [LOW, HIGH];
    const check = (ok, msg) => { if (!ok) throw Error(msg); };
    const i64 = 0x7e, i32 = 0x7f, noResult = 0x40;
    const end = 0x0b, otherwise = 0x05, branch = 0x04;
    const add = 0x7c, sub = 0x7d, mul = 0x7e, div = 0x7f, rem = 0x81;
    const and = 0x83, xor = 0x85, shr = 0x87;
    const eqz = 0x50, eq = 0x51, ne = 0x52, lt = 0x53, gt = 0x55, le = 0x57, ge = 0x59;
    const comparisons = new Map([["==", eq], ["!=", ne], ["<", lt], [">", gt],
                                 ["<=", le], [">=", ge]]);
    const out = [];
    const emit = (...xs) => { for (const x of xs) out.push(x); };
    const u = x => {
        const bytes = [];
        do {
            const b = x & 127;
            x >>>= 7;
            bytes.push(b | (x ? 128 : 0));
        } while (x);
        return bytes;
    };
    function constant(x) {
        check(LOW <= x && x <= HIGH, "integer literal out of range");
        emit(0x42);
        while (true) {
            const b = Number(x & 127n);
            x >>= 7n;
            if ((x === 0n && b < 64) || (x === -1n && b >= 64)) {
                emit(b);
                return;
            }
            emit(b | 128);
        }
    }
    const get = k => emit(0x20, ...u(k));
    const set = k => emit(0x21, ...u(k));
    const tee = k => emit(0x22, ...u(k));
    const trapIf = () => emit(branch, noResult, 0, end);
    // seed, tick count, then scratch registers. Operands for outer
    // expressions stay on the Wasm stack while inner operations run.
    const A = 2, B = 3, R = 4;
    let next = 5;
    const register = () => {
        check(next < 256, "too many local variables");
        return next++;
    };

    function bounds(lo, hi) {
        return lo >= LOW && hi <= HIGH ? [lo, hi] : null;
    }
    function join(a, b) {
        return [a[0] < b[0] ? a[0] : b[0], a[1] > b[1] ? a[1] : b[1]];
    }
    function lowerProduct(a, b) {
        const candidates = [a[0]*b[0], a[1]*b[1], a[1]*b[0], a[0]*b[1]];
        return bounds(candidates.reduce((x,y) => x < y ? x : y),
                      candidates.reduce((x,y) => x > y ? x : y));
    }
    function arithmetic(op, x, y) {
        const range = op === "+" ? bounds(x[0]+y[0], x[1]+y[1]) :
                      op === "-" ? bounds(x[0]-y[1], x[1]-y[0]) : lowerProduct(x,y);
        const ins = op === "+" ? add : op === "-" ? sub : mul;
        if (range) {
            emit(ins);
            return range;
        }
        set(B);
        tee(A);
        get(B);
        emit(ins);
        tee(R);
        if (op === "*") {
            // A product that fits is reversible. The singular MIN / -1
            // trap here is also an overflow in the original product.
            get(B);
            emit(eqz, 0x45, branch, noResult);
            get(R); get(B); emit(div); get(A); emit(ne);
            trapIf();
            emit(end);
        } else {
            // Leave R on the stack and test signed overflow by sign bits.
            get(A); get(op === "+" ? R : B); emit(xor);
            get(op === "+" ? B : A); get(R); emit(xor, and, 0x42, 0, lt);
            trapIf();
        }
        return full;
    }
    function quotient(op, x, y) {
        const isMod = op === "%", d = y[0];
        const positive = d > 0n;
        const range = isMod && positive ? [0n, y[1]-1n] :
                      isMod && y[1] < 0n ? [d+1n, 0n] :
                      !isMod && x[0] >= 0n && positive ?
                        [x[0]/y[1], x[1]/y[0]] : full;
        if (positive && d === y[1] && !(d & (d-1n))) {
            emit(0x1a); // discard the known divisor
            constant(isMod ? d-1n : BigInt(d.toString(2).length-1));
            emit(isMod ? and : shr);
            return range;
        }
        if ((x[0] >= 0n && positive) || (x[1] <= 0n && y[1] < 0n)) {
            emit(isMod ? rem : div);
            return range;
        }
        // Wasm truncates division. With opposite signs and a nonzero
        // remainder, floor division needs q-1 and Python needs r+divisor.
        set(B);
        tee(A);
        get(B); emit(rem); set(R);
        get(R); emit(eqz, 0x45);
        get(A); get(B); emit(xor, 0x42, 0, lt, 0x71);
        if (isMod) {
            emit(branch, i64);
            get(R); get(B); emit(add, otherwise); get(R); emit(end);
        } else {
            emit(0xad); set(R);
            get(A); get(B); emit(div); get(R); emit(sub);
        }
        return range;
    }

    function condition(node, env) {
        const [op, a, b] = node;
        if (comparisons.has(op)) {
            expression(a, env);
            expression(b, env);
            emit(comparisons.get(op));
        } else if (op === "not") {
            condition(a, env);
            emit(0x45);
        } else if (op === "and" || op === "or") {
            condition(a, env);
            emit(branch, i32);
            if (op === "and") {
                condition(b, env);
                emit(otherwise, 0x41, 0);
            } else {
                emit(0x41, 1, otherwise);
                condition(b, env);
            }
            emit(end);
        } else {
            expression(node, env);
            emit(eqz, 0x45);
        }
    }

    function expression(node, env) {
        const [op, a, b, c] = node;
        if (op === "int" || (op === "neg" && a[0] === "int")) {
            const value = op === "int" ? a : a[1];
            check(value.length <= 19, "large integer literal");
            const x = BigInt(value) * (op === "int" ? 1n : -1n);
            constant(x);
            return [x, x];
        }
        if (op === "var") {
            check(env.has(a), "undefined variable " + a);
            const info = env.get(a);
            get(info.index);
            return info.range;
        }
        if (op === "neg") {
            constant(0n);
            return arithmetic("-", [0n, 0n], expression(a, env));
        }
        if (op === "if") {
            condition(a, env);
            emit(branch, i64);
            const yes = expression(b, env);
            emit(otherwise);
            const no = expression(c, env);
            emit(end);
            return join(yes, no);
        }
        check(["+", "-", "*", "//", "%"].includes(op), "expected integer expression");
        const x = expression(a, env);
        const y = expression(b, env);
        return op === "%" || op === "//" ? quotient(op,x,y) : arithmetic(op,x,y);
    }

    function sequence(stmts, env, slots) {
        for (const stmt of stmts) {
            const [op, a, b, c] = stmt;
            if (op === "set") {
                const range = expression(b, env);
                if (!slots.has(a)) slots.set(a, register());
                const index = slots.get(a);
                set(index);
                env.set(a, {index, range});
            } else if (op === "if") {
                condition(a, env);
                emit(branch, noResult);
                const yes = sequence(b, new Map(env), slots);
                emit(otherwise);
                const no = sequence(c, new Map(env), slots);
                emit(end);
                env = new Map();
                for (const [name, info] of yes) {
                    if (no.has(name)) {
                        const range = join(info.range, no.get(name).range);
                        env.set(name, {index:info.index, range});
                    }
                }
            } else {
                throw Error("a rule needs one return at the end");
            }
        }
        return env;
    }

    const n = rules.step.params.length;
    check(n >= 1 && n <= 16 && rules.initial.params.length === 1, "invalid arity");
    const state = Array.from({length:n}, register);

    function compute(rule, params) {
        const slots = new Map(rule.params.map((key,k)=>[key,params[k]]));
        check(slots.size === params.length, "duplicate parameter");
        const inputs = new Map(Array.from(slots, ([key,index])=>[key,{index,range:full}]));
        const env = sequence(rule.body.slice(0,-1), inputs, slots);
        const result = rule.body[rule.body.length-1];
        check(result && result[0] === "return" && result[1].length === n, "invalid return");
        for (const expr of result[1]) expression(expr, env);
        // Return expressions are simultaneous, even on permutations of the state.
        for (let i=n-1; i>=0; --i) set(state[i]);
    }

    compute(rules.initial, [0]);
    emit(0x02, noResult, 0x03, noResult); // block, loop
    get(1);
    emit(eqz, 0x0d, 1); // branch out if ticks == 0
    const stepStart = out.length;
    compute(rules.step, state);
    const stepBytes = BigInt(out.length - stepStart);
    get(1);
    emit(0x42, 1, sub);
    set(1);
    emit(0x0c, 0, end, end);
    for (const i of state) get(i);
    emit(end);

    // One function (seed, ticks) returning the tuple of signed 64-bit fields.
    const section = (id, v) => [id, ...u(v.length), ...v];
    const body = [1, ...u(next-2), i64, ...out];
    const bytes = new Uint8Array([
        0, 97, 115, 109, 1, 0, 0, 0,
        ...section(1, [1, 0x60, 2, i64, i64, n, ...state.map(()=>i64)]),
        ...section(3, [1, 0]),
        ...section(7, [1, 3, 114, 117, 110, 0, 0]),
        ...section(10, [1, ...u(body.length), ...body])
    ]);
    const module = new WebAssembly.Module(bytes);
    const run = new WebAssembly.Instance(module).exports.run;
    return function answer(seed, ticks) {
        check(typeof seed === "bigint" && LOW <= seed && seed <= HIGH, "seed out of range");
        check(typeof ticks === "bigint" && 0n <= ticks && ticks <= 100000000n,
              "ticks must be in 0..100000000");
        // Coarse work limit for unusually long rules. This is not a clock.
        check(ticks * stepBytes <= 200000000000n, "step size times count too large");
        const values = run(seed,ticks);
        return n === 1 ? [values] : values;
    };
}


function solveRuleFile(source, seed, ticks) {
    "use strict";
    const integer = s => {
        if (typeof s !== "string" || s.length > 20 || !/^-?(0|[1-9][0-9]*)$/.test(s)) {
            throw Error("expected a decimal integer");
        }
        return BigInt(s);
    };
    const solve = compileRules(readRules(source));
    const result = solve(integer(seed), integer(ticks));
    return "(" + result.join(", ") + (result.length === 1 ? "," : "") + ")";
}
