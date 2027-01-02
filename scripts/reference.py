"""Render API schema 1 as escaped HTML. Colouring is lexical only."""
from html import escape
import json
import re

KEYWORDS = set("""IMPORT AS PUBLIC PRIVATE LIBRARY SUB FUNCTION BYREF RETURN TYPE END IF THEN ELSE
ELSEIF DO LOOP WHILE FOR NEXT TO STEP SELECT CASE EXIT DIM CONST ASSET AT READONLY WRITEONLY
READWRITE FOREGROUND ZEROPAGE ASM INTERRUPT OVERLAY PRINT GOTO CALL AND OR NOT XOR""".split())
TYPES = set("BYTE WORD SBYTE SWORD INTEGER BOOLEAN STRING POINTER VOID".split())
OPS = set("""LDA LDX LDY STA STX STY ADC SBC CMP CPX CPY INC DEC INX INY DEX DEY BEQ BNE
BCC BCS JMP JSR RTS RTI SEI CLI CLC SEC PHA PLA TAX TXA TAY TYA NOP ASL LSR ROL ROR""".split())
TOKEN = re.compile(r"""'.*|;.*|"(?:[^"\n]|"")*"|\$[\da-fA-F]+|0[xX][\da-fA-F]+|\d+|[a-zA-Z_]\w*|[^\w\s]|\s+|.""")
COPY = '<button type="button" class="copy" hidden aria-label="Copy {}">Copy</button>'


def highlight(source):
    result, asm = [], False
    for line in source.split("\n"):
        previous = ""
        parts = []
        for token in TOKEN.finditer(line):
            raw = token[0]
            key = raw.upper()
            style = ""
            if raw.startswith(("'", ";")):
                style = "comment"
            elif raw.startswith('"'):
                style = "string"
            elif raw[0].isdigit() or raw.startswith("$"):
                style = "number"
            elif key == "ASM":
                style = "keyword"
                asm = previous != "END"
            elif key in KEYWORDS or asm and key in OPS:
                style = "keyword"
            elif key in TYPES or previous in ("AS", "TYPE", "IMPORT", "LIBRARY"):
                style = "type"
            elif previous in ("SUB", "FUNCTION") or line[token.end():].lstrip().startswith("("):
                style = "call"
            elif previous == ".":
                style = "field"
            elif previous == "CONST" or key in ("TRUE", "FALSE"):
                style = "number"
            elif raw in "+-*/=<>#&":
                style = "operator"
            if raw.strip():
                previous = key
            value = escape(raw)
            parts.append(f'<span class="{style}">{value}</span>' if style else value)
        result.append("".join(parts))
    return "\n".join(result)


def code(source, label="Meso BASIC", *, basic=True):
    body = highlight(source) if basic else escape(source)
    return (f'<div class="sample"><div>{escape(label)}{COPY.format(escape(label))}</div>'
            f'<pre tabindex="0"><code>{body}</code></pre></div>')


def command(text):
    return code(text, "Terminal commands", basic=False)


def location(obj):
    loc = obj.get("location")
    if not loc:
        return ""
    return f'<small>{escape(loc["file"])} · {loc["line"]}:{loc["column"]}</small>'


def typed(obj):
    value = obj["type"]
    if "capacity" in obj and "(" not in value:
        value += f'({obj["capacity"]})'
    return value


def signature(s):
    kind, name = s["kind"], s["name"]
    if kind in ("function", "procedure"):
        args = ", ".join(("BYREF " if p["byref"] else "") + p["name"] + " AS " + typed(p)
                         for p in s["parameters"])
        if kind == "procedure":
            return f"SUB {name}({args})"
        return f'FUNCTION {name}({args}) AS {s["returnType"]}'
    if kind == "record":
        fields = "".join(f'\n    {f["name"]} AS {typed(f)}' for f in s["fields"])
        return f"TYPE {name}{fields}\nEND TYPE"
    if kind == "constant":
        return f'CONST {name} AS {s["type"]} = {str(s["value"]).upper()}'
    if kind == "variable":
        dims = ", ".join(f'{d["lower"]} TO {d["upper"]}' for d in s.get("dimensions", []))
        bounds = f"({dims})" if dims else ""
        address = " AT $" + format(s["address"], "04X") if "address" in s else ""
        return f'DIM {name}{bounds} AS {s.get("elementType", typed(s))}{address}'
    return f'ASSET {name} AS {s["format"]}'


def tags(obj):
    out = '<strong class="warning">Deprecated</strong>' if obj.get("deprecated") else ""
    for key, values in sorted(obj.get("tags", {}).items()):
        for value in values:
            if key.lower() == "example":
                out += code(value, "Example")
            else:
                title = {"sideeffect":"Side effect", "see":"See also"}.get(key, key.capitalize())
                out += f'<p><b>{escape(title)}</b> {escape(value)}</p>'
    return out


def members(s, records):
    fields = s["kind"] == "record"
    items = s.get("fields" if fields else "parameters", [])
    if not items:
        return ""
    header = "<th>Field</th><th>Offset</th>" if fields else "<th>Parameter</th>"
    out = f'<div class="scroll" tabindex="0"><table><thead><tr>{header}<th>Type</th><th>Description</th></tr></thead><tbody>'
    for entry in items:
        key = entry["type"].upper()
        value = escape(typed(entry))
        if key in records:
            value = f'<a href="#{escape(key)}">{value}</a>'
        if entry.get("byref"):
            value = "BYREF " + value
        if entry.get("optional"):
            value += " (optional)"
        out += f'<tr><th scope="row">{escape(entry["name"])}</th>'
        if fields:
            out += f'<td>{entry["offset"]}</td>'
        out += f'<td>{value}</td><td>{escape(entry.get("description") or "—")}{tags(entry)}</td></tr>'
    return out + "</tbody></table></div>"


def symbol(s, records, page):
    key = escape(s["id"])
    out = (f'<article class="symbol" id="{key}"><div class="eyebrow">{escape(s["kind"])}</div>'
           f'<h4><a href="{page}#{key}">{escape(s["name"])} <span aria-hidden="true">#</span></a></h4>')
    if s["description"]:
        out += f'<p>{escape(s["description"])}</p>'
    out += code(signature(s), "Declaration") + members(s, records)
    facts = []
    for field in ("returnType", "access", "address", "size", "capacity", "interrupt", "overlay",
                  "foreground", "zeropage", "intrinsic", "format", "path", "options", "metadata", "sha256"):
        if field not in s or s[field] is False or s[field] == "":
            continue
        value = s[field]
        if isinstance(value, dict):
            value = json.dumps(value, sort_keys=True, ensure_ascii=False)
        label = {"returnType":"Returns", "size":"Bytes", "path":"Source asset",
                 "sha256":"Data SHA-256"}.get(field, field.capitalize())
        facts.append(f'<dt>{label}</dt><dd>{escape(str(value))}</dd>')
    if facts:
        out += '<dl>' + "".join(facts) + "</dl>"
    return out + tags(s) + location(s) + "</article>"


def reference(row, page):
    records = {s["id"] for api in row["api"].values() for s in api["symbols"] if s["kind"] == "record"}
    out = '<section id="api"><h2>API reference</h2>'
    if not row["api"]:
        return out + "<p>No library exports recorded.</p></section>"
    for ns in row["exports"]:
        api = row["api"][ns]
        out += (f'<h3 id="ns-{escape(ns)}">{escape(ns)}</h3>'
                f'<p>Compiler {escape(api["compiler"])} · API schema {api["schema"]}</p>')
        if api["imports"]:
            out += '<p>Imports ' + escape(", ".join(api["imports"])) + '</p>'
        out += '<div class="jumps">' + "".join(
            f'<a href="#{escape(s["id"])}">{escape(s["name"])}</a>' for s in api["symbols"]) + "</div>"
        out += "".join(symbol(s, records, page) for s in api["symbols"])
    return out + "</section>"
