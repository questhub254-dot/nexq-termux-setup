"""Parser for XENQ declarations, output, WEB nodes, and PAINT instructions."""

from __future__ import annotations

import re

from .lexer import LexError, Token, tokenize
from .model import Diagnostic, Program, Statement, WebPage

MAX_SOURCE_CHARS = 250_000
MAX_LINES = 5_000
MAX_WEB_NODES = 300
IDENTIFIER = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{0,47}$")
VARIABLE = re.compile(r"^[A-Za-z_]\w*$")
TYPES = {"Text", "Int", "Float", "Bool"}
WEB_KINDS = {"container", "heading", "paragraph", "button", "link"}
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
    web_nodes: dict[str, tuple[str, str | None, int, str | None, str | None]] = {}
    page_ids: dict[str, WebPage] = {}
    explicit_pages = False
    active_page_id: str | None = None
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
                if len(tokens) == 3 and tokens[2].quoted:
                    if explicit_pages:
                        _diag(program, number, tokens[0], 'Use `web page id "Page title"` when a site declares multiple pages.', "web")
                        continue
                    program.title = tokens[2].value[:120]
                    program.statements.append(Statement("web_page_legacy", number, tuple(tokens)))
                    continue
                if len(tokens) != 4 or tokens[2].quoted or not IDENTIFIER.fullmatch(tokens[2].value) or not tokens[3].quoted:
                    _diag(program, number, tokens[0], 'Use `web page id "Page title"` to declare a route.', "web")
                    continue
                page_id = tokens[2].value
                if page_id in page_ids or page_id in web_nodes or page_id == "page":
                    _diag(program, number, tokens[2], f'Page ID "{page_id}" is already in use or reserved.', "web")
                    continue
                page = WebPage(page_id, tokens[3].value[:120], page_id, number)
                page_ids[page_id] = page
                program.pages.append(page)
                explicit_pages = True
                active_page_id = page_id
                program.statements.append(Statement("web_page", number, tuple(tokens)))
                continue
            if subtype == "link":
                # web link <id> "Label" to <page-id> [in <container-id>]
                has_parent = len(tokens) == 8
                valid_length = len(tokens) in {6, 8}
                node_id = tokens[2] if len(tokens) > 2 else None
                label = tokens[3] if len(tokens) > 3 else None
                to_token = tokens[4] if len(tokens) > 4 else None
                destination = tokens[5] if len(tokens) > 5 else None
                parent = tokens[7] if has_parent else None
                in_token = tokens[6] if has_parent else None
                valid = (valid_length and node_id is not None and not node_id.quoted and IDENTIFIER.fullmatch(node_id.value)
                         and label is not None and label.quoted and to_token is not None and to_token.value == "to"
                         and destination is not None and not destination.quoted and IDENTIFIER.fullmatch(destination.value)
                         and (not has_parent or (in_token is not None and in_token.value == "in" and parent is not None and not parent.quoted and IDENTIFIER.fullmatch(parent.value))))
                if not valid:
                    _diag(program, number, tokens[0], 'Use `web link id "Label" to page-id [in container-id]`.', "web")
                    continue
                assert node_id is not None and destination is not None
                if node_id.value in web_nodes or node_id.value in page_ids:
                    _diag(program, number, node_id, f'WEB ID "{node_id.value}" is already in use.', "web")
                    continue
                if len(web_nodes) >= MAX_WEB_NODES:
                    _diag(program, number, tokens[0], f"A page can contain at most {MAX_WEB_NODES} elements.", "web")
                    continue
                web_nodes[node_id.value] = ("link", parent.value if parent else active_page_id, number, destination.value, label.value)
                program.statements.append(Statement("web_node", number, tuple(tokens)))
                continue
            if subtype not in WEB_KINDS:
                _diag(program, number, tokens[1], "Supported WEB statements: page, container, heading, paragraph, button, link.", "web")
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
            if target.value in web_nodes or target.value in page_ids:
                _diag(program, number, target, f'Element ID "{target.value}" is already in use.', "web")
                continue
            if len(web_nodes) >= MAX_WEB_NODES:
                _diag(program, number, tokens[0], f"A page can contain at most {MAX_WEB_NODES} elements.", "web")
                continue
            parent_id = parent.value if parent else active_page_id
            web_nodes[target.value] = (subtype, parent_id, number, None, text.value if text else None)
            program.statements.append(Statement("web_node", number, tuple(tokens)))
        elif command in PAINT_WORDS:
            program.statements.append(Statement("paint", number, tuple(tokens)))
        else:
            _diag(program, number, tokens[0], f'Unknown XENQ statement "{tokens[0].value}". Supported core statements: qen, thar, zha, web, and PAINT commands.')

    for element_id, web_node in web_nodes.items():
        kind, parent_id, line_number, destination, _ = web_node
        if kind == "link" and destination not in page_ids:
            _diag(program, line_number, None, f'Link target page "{destination}" does not exist.', "web")
        if parent_id and parent_id not in web_nodes:
            if parent_id not in page_ids:
                _diag(program, line_number, None, f'Parent "{parent_id}" for "{element_id}" does not exist.', "web")
        elif parent_id and parent_id in web_nodes and web_nodes[parent_id][0] not in {"container"}:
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
            if parent in page_ids:
                break
            parent = web_nodes[parent][1]
    return program
