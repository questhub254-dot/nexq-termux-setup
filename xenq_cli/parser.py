"""Parser for XENQ declarations, output, WEB nodes, and PAINT instructions."""

from __future__ import annotations

import re

from .lexer import LexError, Token, tokenize
from .model import Diagnostic, Program, Statement

MAX_SOURCE_CHARS = 250_000
MAX_LINES = 5_000
MAX_WEB_NODES = 300
IDENTIFIER = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{0,47}$")
VARIABLE = re.compile(r"^[A-Za-z_]\w*$")
TYPES = {"Text", "Int", "Float", "Bool"}
WEB_KINDS = {"container", "heading", "paragraph", "button"}
PAINT_WORDS = {
    "rang", "back", "size", "font", "align", "space", "glow", "bord", "width", "height",
    "round", "opacity", "shadow", "display", "position",
}


def _diag(program: Program, line: int, token: Token | None, message: str, kind: str = "code") -> None:
    program.diagnostics.append(Diagnostic(line, token.column if token else 1, message, kind))


def parse(source: str) -> Program:
    program = Program()
    if len(source) > MAX_SOURCE_CHARS:
        _diag(program, 1, None, f"Source exceeds the {MAX_SOURCE_CHARS:,} character limit.")
        return program
    lines = source.splitlines()
    if len(lines) > MAX_LINES:
        _diag(program, MAX_LINES + 1, None, f"Programs are limited to {MAX_LINES:,} lines.")
        return program

    declarations: dict[str, int] = {}
    web_nodes: dict[str, tuple[str, str | None, int]] = {}
    for number, line in enumerate(lines, start=1):
        try:
            tokens = tokenize(line)
        except LexError as error:
            _diag(program, number, None, str(error))
            continue
        if not tokens:
            continue
        command = tokens[0].value.lower()
        if command in {"qen", "thar"}:
            if (len(tokens) != 6 or not VARIABLE.fullmatch(tokens[1].value) or tokens[1].quoted
                    or tokens[2].value != ":" or tokens[3].value not in TYPES
                    or tokens[4].value.upper() != "@VEX"):
                _diag(program, number, tokens[0], 'Declaration syntax: qen name : Text @VEX "value" (types: Text, Int, Float, Bool).')
                continue
            value = tokens[5]
            type_name = tokens[3].value
            valid = (value.quoted if type_name == "Text" else
                     bool(re.fullmatch(r"-?\d+", value.value)) and len(value.value) <= 256 and not value.quoted if type_name == "Int" else
                     bool(re.fullmatch(r"-?\d+(?:\.\d+)?", value.value)) and len(value.value) <= 256 and not value.quoted if type_name == "Float" else
                     value.value in {"true", "false"} and not value.quoted)
            if not valid:
                expected = "a quoted string" if type_name == "Text" else f"a valid {type_name}"
                _diag(program, number, value, f"{tokens[1].value} must be {expected}.")
                continue
            program.statements.append(Statement("declare", number, tuple(tokens)))
            declarations[tokens[1].value] = number
        elif command == "zha":
            if (len(tokens) < 4 or tokens[1].value.upper() != "@ITH"
                    or tokens[-1].value.removesuffix(";").upper() != "@ORU"):
                _diag(program, number, tokens[0], "Output syntax: zha @ITH value @ORU.")
                continue
            program.statements.append(Statement("output", number, tuple(tokens)))
        elif command == "web":
            if len(tokens) < 2:
                _diag(program, number, tokens[0], "Use `web page`, `web container`, `web heading`, `web paragraph`, or `web button`.", "web")
                continue
            subtype = tokens[1].value.lower()
            if subtype == "page":
                if len(tokens) != 3 or not tokens[2].quoted:
                    _diag(program, number, tokens[0], 'Use `web page "Page title"`.', "web")
                    continue
                program.title = tokens[2].value[:120]
                program.statements.append(Statement("web_page", number, tuple(tokens)))
                continue
            if subtype not in WEB_KINDS:
                _diag(program, number, tokens[1], "Supported WEB elements: container, heading, paragraph, button.", "web")
                continue
            is_container = subtype == "container"
            has_parent = len(tokens) == (5 if is_container else 6)
            correct_count = len(tokens) in ((3, 5) if is_container else (4, 6))
            target = tokens[2] if len(tokens) > 2 else None
            text = None if is_container or len(tokens) < 4 else tokens[3]
            parent_index = 3 if is_container else 4
            parent = tokens[parent_index + 1] if has_parent else None
            in_token = tokens[parent_index] if has_parent else None
            valid = (correct_count and target is not None and not target.quoted and IDENTIFIER.fullmatch(target.value)
                     and (is_container or (text is not None and text.quoted))
                     and (not has_parent or (in_token.value == "in" and parent is not None and not parent.quoted and IDENTIFIER.fullmatch(parent.value))))
            if not valid:
                example = "web container id [in parent]" if is_container else f'web {subtype} id "text" [in parent]'
                _diag(program, number, tokens[0], f"Use `{example}`.", "web")
                continue
            assert target is not None
            if target.value == "page":
                _diag(program, number, target, 'The element ID "page" is reserved.', "web")
                continue
            if target.value in web_nodes:
                _diag(program, number, target, f'Element ID "{target.value}" is already in use.', "web")
                continue
            if len(web_nodes) >= MAX_WEB_NODES:
                _diag(program, number, tokens[0], f"A page can contain at most {MAX_WEB_NODES} elements.", "web")
                continue
            parent_id = parent.value if parent else None
            web_nodes[target.value] = (subtype, parent_id, number)
            program.statements.append(Statement("web_node", number, tuple(tokens)))
        elif command in PAINT_WORDS:
            program.statements.append(Statement("paint", number, tuple(tokens)))
        else:
            _diag(program, number, tokens[0], f'Unknown XENQ statement "{tokens[0].value}". Supported core statements: qen, thar, zha, web, and PAINT commands.')

    for element_id, web_node in web_nodes.items():
        parent_id, line_number = web_node[1], web_node[2]
        if parent_id and parent_id not in web_nodes:
            _diag(program, line_number, None, f'Parent "{parent_id}" for "{element_id}" does not exist.', "web")
        elif parent_id and web_nodes[parent_id][0] != "container":
            _diag(program, line_number, None, f'Parent "{parent_id}" must be a container.', "web")
        depth = 0
        seen = {element_id}
        parent = parent_id
        while parent in web_nodes:
            if parent in seen:
                _diag(program, line_number, None, f'Element nesting contains a cycle involving "{parent}".', "web")
                break
            seen.add(parent)
            depth += 1
            if depth > 12:
                _diag(program, line_number, None, "Element nesting is limited to 12 levels.", "web")
                break
            parent = web_nodes[parent][1]
    return program
