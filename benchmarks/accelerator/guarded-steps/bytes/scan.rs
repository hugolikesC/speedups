// Reuse the restricted expression parser, definite-assignment checks and
// checked evaluation for the setup and final result of an ordinary byte scan.
pub struct Scan {
    pub initial: Vec<i64>,
    pub step: Rule,
    finish: Rule,
    tuple: bool,
}

fn assignments(
    rows: Vec<Row<'_>>,
    keys: &mut Vec<String>,
    source: &str,
    index: &str,
) -> Parsed<Vec<Stmt>> {
    let mut out = Vec::new();
    for mut row in rows {
        if row.level != 1 {
            return Err(error(row.line, "expected one scalar assignment"));
        }
        let s = row.simple(1)?;
        let Stmt::Set(key, _) = &s else {
            return Err(error(row.line, "unexpected return"));
        };
        if key == source || key == index {
            return Err(error(
                row.line,
                "cannot overwrite input or iteration variable",
            ));
        }
        if !keys.contains(key) {
            keys.push(key.clone());
        }
        if keys.len() > 16 {
            return Err("too many named fields".into());
        }
        out.push(s);
    }
    Ok(out)
}

fn byte_body(rows: Vec<Row<'_>>, input: &str, index: &str) -> Parsed<Vec<Stmt>> {
    for row in &rows {
        if row.tokens.contains(&input) || row.tokens.first() == Some(&index) {
            return Err(error(
                row.line,
                "input must only appear in the loop header and the item is read-only",
            ));
        }
    }
    let mut block = Block {
        rows: rows.into_iter().peekable(),
        fields: 1,
        returned: false,
    };
    let out = block.suite(2, 0, 1)?;
    if block.returned || block.rows.next().is_some() {
        return Err("unexpected return or trailing body".into());
    }
    Ok(out)
}

pub fn scan(bytes: &[u8], function: &str, seed: i64) -> Parsed<Scan> {
    if bytes.is_empty()
        || bytes.len() > 131072
        || bytes.iter().any(|&b| !matches!(b, 9 | 10 | 13 | 32..=126))
    {
        return Err("expected trusted ASCII source up to 131072 bytes".into());
    }
    let text = std::str::from_utf8(bytes)
        .map_err(|_| "invalid input")?
        .replace("\r\n", "\n");
    if text.contains('\r') {
        return Err("unsupported line ending".into());
    }
    // A trusted independent control can contain arbitrary Python expressions
    // and string literals. Its first line and following indentation must mark
    // an unambiguous second and final definition.
    let mut target = text.as_str();
    if let Some((first, rest)) = text.split_once("\ndef control(data, seed):\n") {
        if function == "control"
            || rest
                .lines()
                .any(|s| !s.is_empty() && !s.starts_with(' ') && !s.starts_with('#'))
        {
            return Err("expected one independent reference definition".into());
        }
        target = first;
    }
    let source = isolate(target, function)?;
    let [_, mut rows] = collect(&source)?;
    if rows.len() < 4 {
        return Err("missing byte loop".into());
    }
    let params = parameters(rows.remove(0))?;
    let [data, scalar] = &params[..] else {
        return Err("expected a bytes and a seed parameter".into());
    };
    let (results, tuple) = terminal(rows.pop().ok_or("missing return")?)?;
    let at = rows
        .iter()
        .position(|r| r.level == 1 && r.peek() == "for")
        .ok_or("missing byte loop")?;
    let mut middle = rows.split_off(at);
    let mut head = middle.remove(0);
    head.expect("for")?;
    let index = head.name()?;
    head.expect("in")?;
    head.expect(data)?;
    head.expect(":")?;
    head.finish()?;
    if params.contains(&index) {
        return Err("use a fresh item name".into());
    }
    let cut = middle
        .iter()
        .position(|r| r.level < 2)
        .unwrap_or(middle.len());
    let after = middle.split_off(cut);
    let mut names = vec![scalar.clone()];
    let pre = assignments(rows, &mut names, data, &index)?;
    let returns: Vec<_> = names.iter().cloned().map(Expr::Var).collect();
    let initial = evaluate(&params[1..], &[seed], pre, returns.clone())?;
    let mut body = byte_body(middle, data, &index)?;
    body.push(Stmt::Return(returns));
    let mut step = Rule {
        params: names.clone(),
        body,
    };
    step.params.push(index.clone());
    let mut finish = Rule {
        params: names.clone(),
        body: assignments(after, &mut names, data, &index)?,
    };
    finish.body.push(Stmt::Return(results));
    Ok(Scan {
        initial,
        step,
        finish,
        tuple,
    })
}

impl Scan {
    pub fn result(&self, state: &[i64]) -> Parsed<String> {
        let Some(Stmt::Return(results)) = self.finish.body.last() else {
            return Err("no return".into());
        };
        let output = Interpreter::new(&self.finish, state.len(), results.len())?.run(state)?;
        if !self.tuple {
            return Ok(output[0].to_string());
        }
        let comma = if output.len() == 1 { "," } else { "" };
        Ok(format!(
            "({}{comma})",
            output
                .iter()
                .map(i64::to_string)
                .collect::<Vec<_>>()
                .join(", ")
        ))
    }
}
