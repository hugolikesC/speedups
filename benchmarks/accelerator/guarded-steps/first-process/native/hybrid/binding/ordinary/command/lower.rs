// These routines live inside the same module as the unmodified rule reader.
// We reuse its lexer, arithmetic grammar, block checks and expression limits.
use crate::interpreter::Interpreter;
use std::collections::BTreeSet;

pub struct Answer {
    pub value: String,
    pub work: stepfast::Work,
}

fn plain_name(key: &str) -> bool {
    !reserved(key)
        && !key.is_empty()
        && key.len() <= 128
        && !key.as_bytes()[0].is_ascii_digit()
        && key.bytes().all(word)
}

// First definition is the selected isolated function. Later independent
// definitions in a trusted file have simple headers and supply no globals.
fn isolate(source: &str, chosen: &str) -> Parsed<String> {
    if !plain_name(chosen) || chosen == "range" {
        return Err("expected a plain function name".into());
    }
    let mut selected = None;
    let mut doc = false;
    let mut output = String::new();
    for (i, line) in source.lines().enumerate() {
        let trim = line.trim_start_matches(' ');
        if i < 2 && trim.starts_with('#') && trim.contains("coding") {
            return Err(error(i + 1, "use plain ASCII without coding cookies"));
        }
        if trim.is_empty() || trim.starts_with('#') {
            continue;
        }
        if selected.is_none() && !doc && line.starts_with("\"\"\"") {
            if line.len() < 6
                || !line.ends_with("\"\"\"")
                || line[3..line.len() - 3].contains(['"', '\\'])
            {
                return Err(error(i + 1, "use a simple one-line description"));
            }
            doc = true;
            continue;
        }
        if selected == Some(false)
            && line.starts_with(' ')
            && trim.starts_with("\"\"\"")
            && trim.len() >= 6
            && trim.ends_with("\"\"\"")
            && !trim[3..trim.len() - 3].contains(['"', '\\'])
        {
            continue;
        }
        let code = line.split('#').next().unwrap_or("").trim_end_matches(' ');
        if code.contains(['"', '\'', '\\', '\t']) {
            return Err(error(i + 1, "unsupported quote, tab or line continuation"));
        }
        if code.starts_with(' ') {
            match selected {
                None => return Err(error(i + 1, "expected a function header")),
                Some(true) => {
                    output.push_str(code);
                    output.push('\n');
                }
                Some(false) => {}
            }
        } else {
            let (name, args) = code
                .strip_prefix("def ")
                .and_then(|v| v.split_once('('))
                .ok_or_else(|| error(i + 1, "only plain definitions allowed"))?;
            let name = name.trim_matches(' ');
            let arguments = args
                .strip_suffix("):")
                .ok_or_else(|| error(i + 1, "expected a simple header"))?;
            if !plain_name(name)
                || name == "range"
                || arguments
                    .split(',')
                    .any(|part| !part.trim().is_empty() && !plain_name(part.trim()))
            {
                return Err(error(i + 1, "expected undecorated positional parameters"));
            }
            if selected.is_none() {
                if name != chosen {
                    return Err(error(i + 1, "choose the first function"));
                }
                selected = Some(true);
                output.push_str("def step(");
                output.push_str(args);
                output.push('\n');
            } else {
                if name == chosen {
                    return Err(error(i + 1, "duplicate selected function"));
                }
                selected = Some(false);
            }
        }
    }
    if selected.is_none() {
        return Err("no function".into());
    }
    Ok(output)
}

// Compile just a handful of scalar setup or return expressions as checked
// stack instructions. This does not invoke the compiler for a loop.
fn evaluate(
    params: &[String],
    args: &[i64],
    mut body: Vec<Stmt>,
    result: Vec<Expr>,
) -> Parsed<Vec<i64>> {
    let n = result.len();
    body.push(Stmt::Return(result));
    let rule = Rule {
        params: params.to_vec(),
        body,
    };
    let mut eval = Interpreter::new(&rule, args.len(), n)?;
    debug_assert!(eval.nodes <= 4096);
    eval.run(args)
}

fn parameters(mut row: Row<'_>) -> Parsed<Vec<String>> {
    row.expect("def")?;
    row.expect("step")?;
    row.expect("(")?;
    let mut params = Vec::new();
    while row.peek() != ")" {
        let key = row.name()?;
        if params.len() >= 16 || params.contains(&key) || key == "range" {
            return Err(error(row.line, "invalid function parameters"));
        }
        params.push(key);
        if !row.take(",") {
            break;
        }
    }
    row.expect(")")?;
    row.expect(":")?;
    row.finish()?;
    Ok(params)
}

fn range(mut row: Row<'_>) -> Parsed<(String, Vec<Expr>)> {
    row.expect("for")?;
    let index = row.name()?;
    if index == "range" {
        return Err(error(row.line, "range is reserved"));
    }
    row.expect("in")?;
    row.expect("range")?;
    row.expect("(")?;
    let mut parts = Vec::new();
    loop {
        if parts.len() >= 3 {
            return Err(error(row.line, "invalid range"));
        }
        parts.push(row.value()?);
        if !row.take(",") || row.peek() == ")" {
            break;
        }
    }
    row.expect(")")?;
    row.expect(":")?;
    row.finish()?;
    Ok((index, parts))
}

struct Span {
    first: i64,
    stride: i64,
    count: i64,
    last: Option<i64>,
}

fn span(parts: &[i64]) -> Parsed<Span> {
    let (first, stop, stride) = match *parts {
        [n] => (0, n, 1),
        [a, b] => (a, b, 1),
        [a, b, s] if s != 0 => (a, b, s),
        _ => return Err("invalid range".into()),
    };
    let delta = i128::from(stop) - i128::from(first);
    let distance = if stride > 0 { delta } else { -delta };
    let count = if distance <= 0 {
        0
    } else {
        1 + (distance - 1) / i128::from(stride).abs()
    };
    if count > 100_000_000 {
        return Err("too many iterations".into());
    }
    let last = if count == 0 {
        None
    } else {
        let value = i128::from(first) + (count - 1) * i128::from(stride);
        Some(i64::try_from(value).map_err(|_| "invalid last index")?)
    };
    Ok(Span {
        first,
        stride,
        count: count as i64,
        last,
    })
}

fn terminal(mut row: Row<'_>) -> Parsed<(Vec<Expr>, bool)> {
    if row.level != 1 {
        return Err(error(row.line, "expected final return"));
    }
    row.expect("return")?;
    while row.wrapped() {
        row.pos += 1;
        row.tokens.pop();
    }
    let mut items = Vec::new();
    let mut tuple = false;
    loop {
        if items.len() >= 16 {
            return Err(error(row.line, "too many results"));
        }
        items.push(row.value()?);
        if !row.take(",") {
            break;
        }
        tuple = true;
        if row.peek().is_empty() {
            break;
        }
    }
    row.finish()?;
    Ok((items, tuple))
}

// Compile-time substitution is valid only for arguments or initialized locals
// with no write anywhere in the loop. A write on an untaken arm still counts.
fn lower(
    rows: &[Row<'_>],
    keys: &[String],
    values: &[i64],
    index: &str,
    span: &Span,
    tail: &BTreeSet<&str>,
) -> Parsed<(String, Vec<usize>, Vec<String>)> {
    let mut writes = BTreeSet::new();
    let mut seen = BTreeSet::new();
    for row in rows {
        if !(2..=34).contains(&row.level) || row.tokens.is_empty() {
            return Err(error(row.line, "invalid loop indentation"));
        }
        let first = row.tokens[0];
        if !matches!(first, "if" | "elif" | "else") {
            if first == index || !plain_name(first) || first == "range" {
                return Err(error(row.line, "expected a scalar assignment"));
            }
            writes.insert(first);
        }
        for &token in &row.tokens {
            if token == "range" {
                return Err(error(row.line, "no calls in the loop"));
            }
            seen.insert(token);
        }
    }
    let mut mutable = Vec::new();
    let mut state = Vec::new();
    let mut init = Vec::new();
    let mut constants = std::collections::BTreeMap::new();
    for (i, (k, x)) in keys.iter().zip(values).enumerate() {
        if k == index {
            continue;
        }
        if writes.contains(k.as_str()) {
            state.push(k.clone());
            init.push(x.to_string());
            mutable.push(i);
        } else if seen.contains(k.as_str()) {
            constants.insert(k.as_str(), format!("({x})"));
        }
    }
    let uses_index = seen.contains(index);
    if uses_index {
        state.push(index.to_string());
        init.push(span.first.to_string());
    }
    // Return a value first bound inside the loop using an unused input
    // register. Its actual name is never a parameter, so the interpreter
    // still checks that every path assigns it before it can be read.
    let mut returned = state.clone();
    let mut captured = Vec::new();
    if span.count > 0 {
        for &key in &writes {
            if !tail.contains(key) || keys.iter().any(|v| v == key) {
                continue;
            }
            let mut dummy = format!("_store{}", state.len());
            while seen.contains(dummy.as_str()) {
                dummy.push('_');
            }
            state.push(dummy);
            init.push("0".to_string());
            captured.push(key.to_owned());
            returned.push(key.to_owned());
        }
    }
    if state.is_empty() {
        let mut key = String::from("_unused");
        while seen.contains(key.as_str()) {
            key.push('_');
        }
        returned.push(key.clone());
        state.push(key);
        init.push("0".to_owned());
    }
    if state.len() > 16 {
        return Err("too many live integers".into());
    }
    let fields = state.join(", ");
    let mut rule = format!(
        "def initial(seed):\n    return {},\ndef step({fields}):\n",
        init.join(", ")
    );
    for row in rows {
        rule.push_str(&"    ".repeat(row.level - 1));
        for &token in &row.tokens {
            if let Some(text) = constants.get(token) {
                rule.push_str(text);
            } else {
                rule.push_str(token);
            }
            rule.push(' ');
        }
        rule.push('\n');
        if rule.len() > 131072 {
            return Err("lowered file too large".into());
        }
    }
    if uses_index {
        // A terminating range can overshoot the machine integer limit. Never
        // require a value of the index after the last real iteration.
        if let Some(last) = span
            .last
            .filter(|last| last.checked_add(span.stride).is_none())
        {
            rule.push_str(&format!(
                "    {index} += {} if {index} != {last} else 0\n",
                span.stride
            ));
        } else {
            rule.push_str(&format!("    {index} += {}\n", span.stride));
        }
    }
    rule.push_str(&format!("    return {},\n", returned.join(", ")));
    Ok((rule, mutable, captured))
}

pub fn solve(input: &[u8], chosen: &str, args: &[i64]) -> Parsed<Answer> {
    if input.is_empty() || input.len() > 131072 || !input.is_ascii() || input.contains(&0) {
        return Err("use 1 to 131072 trusted ASCII bytes".into());
    }
    let text = std::str::from_utf8(input)
        .map_err(|_| "invalid input")?
        .replace("\r\n", "\n");
    if text.contains('\r') {
        return Err("unsupported line ending".into());
    }
    let source = isolate(&text, chosen)?;
    let [_, mut body] = collect(&source)?;
    if body.len() < 4 {
        return Err("expected a loop and a return".into());
    }
    let params = parameters(body.remove(0))?;
    if params.len() != args.len() {
        return Err("incorrect number of arguments".into());
    }
    let return_line = body.pop().ok_or("missing return")?;
    let mut tail: BTreeSet<&str> = return_line.tokens.iter().copied().collect();
    let (result, tuple) = terminal(return_line)?;
    let at = body
        .iter()
        .position(|r| r.level == 1 && r.peek() == "for")
        .ok_or("missing range loop")?;
    let mut middle = body.split_off(at);
    let (index, parts) = range(middle.remove(0))?;
    let cut = middle
        .iter()
        .position(|row| row.level < 2)
        .unwrap_or(middle.len());
    let after = middle.split_off(cut);
    if middle.is_empty() {
        return Err("empty loop".into());
    }
    let mut keys = params.clone();
    let mut pre = Vec::new();
    for mut row in body {
        if row.level != 1 {
            return Err(error(row.line, "expected initial assignment"));
        }
        let s = row.simple(1)?;
        match &s {
            Stmt::Set(key, _) if key != "range" => {
                if !keys.contains(key) {
                    keys.push(key.clone());
                }
                if keys.len() > 16 {
                    return Err("too many initial names".into());
                }
            }
            _ => return Err(error(row.line, "expected initial assignment")),
        }
        pre.push(s);
    }
    let mut values = if keys.is_empty() {
        Vec::new()
    } else {
        evaluate(
            &params,
            args,
            pre,
            keys.iter().cloned().map(Expr::Var).collect(),
        )?
    };
    let limits = evaluate(&keys, &values, vec![], parts)?;
    let span = span(&limits)?;
    for row in &after {
        tail.extend(row.tokens.iter().copied());
    }
    let (rule, indices, captured) = lower(&middle, &keys, &values, &index, &span, &tail)?;
    let update = stepfast::run(rule.as_bytes(), 0, span.count)?;
    values.extend_from_slice(&update.state[update.state.len() - captured.len()..]);
    keys.extend(captured);
    for (slot, value) in indices.into_iter().zip(update.state) {
        values[slot] = value;
    }
    if let Some(last) = span.last {
        if let Some(i) = keys.iter().position(|name| name == &index) {
            values[i] = last;
        } else {
            keys.push(index);
            values.push(last);
        }
    }
    let mut post = Vec::new();
    for mut row in after {
        if row.level != 1 {
            return Err(error(row.line, "expected trailing assignment"));
        }
        let s = row.simple(1)?;
        if !matches!(&s,Stmt::Set(key,_) if key!="range") {
            return Err(error(row.line, "invalid trailing assignment"));
        }
        post.push(s);
    }
    let out = evaluate(&keys, &values, post, result)?;
    let value = if tuple {
        let fields = out
            .iter()
            .map(i64::to_string)
            .collect::<Vec<_>>()
            .join(", ");
        let comma = if out.len() == 1 { "," } else { "" };
        format!("({fields}{comma})")
    } else {
        out[0].to_string()
    };
    Ok(Answer {
        value,
        work: update.work,
    })
}
