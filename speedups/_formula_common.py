"""Common checks run before a shortcut, including its fallback path."""
import keyword


def clean(source,params):
    if type(source) is not str or type(params) is not dict:
        raise TypeError("use a plain source string and parameter dictionary")
    if not 1 <= len(source) <= 1024 or not source.isascii():
        raise ValueError("use 1 to 1024 ASCII characters")
    if any(not (ch.isalnum() or ch in " _()+-*/<>=!") for ch in source):
        raise ValueError("unexpected character")
    if not 1 <= len(params) <= 64:
        raise ValueError("use 1 to 64 parameters")
    for k,v in params.items():
        if type(k) is not str or type(v) is not int:
            raise TypeError("use plain names and integers")
        if not 1 <= len(k) <= 64 or not k.isascii() or not k[0].isalpha() or not k.isidentifier():
            raise ValueError("bad parameter name")
        if keyword.iskeyword(k) or k in ("x","y","sum","range","None","False","True"):
            raise ValueError("reserved parameter name")
        if abs(v) > 10**15:
            raise ValueError("parameter exceeds 10**15 in magnitude")
    return source.strip(" ")


def with_fallback(parse,reference):
    def run(source,params):
        source = clean(source,params)
        value = parse(source,params)
        if value is not None:
            return value
        return reference(source,params)
    return run
