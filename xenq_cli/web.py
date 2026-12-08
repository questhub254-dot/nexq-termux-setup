"""Safe static HTML renderer for the supported XENQ WEB + PAINT subset."""

from __future__ import annotations

from html import escape

from .model import Program

TAGS = {"container": "section", "heading": "h1", "paragraph": "p", "button": "button"}
BASE_CSS = """
*{box-sizing:border-box}
html,body{margin:0;min-height:100%;font-family:"Space Grotesk",system-ui,sans-serif;color:#e8e7f2;background:#10101c}
body{min-height:100vh}
.xenq-page{min-height:100vh;padding:clamp(20px,5vw,64px);overflow:hidden}
.xenq-node{box-sizing:border-box;max-width:100%}
[data-kind="container"]{display:flex;flex-direction:column;gap:12px;margin-inline:auto}
[data-kind="heading"]{font-size:clamp(30px,6vw,52px);line-height:1.08;margin:0 0 12px;font-weight:700;letter-spacing:.02em}
[data-kind="paragraph"]{font-size:16px;line-height:1.65;margin:0 0 12px;color:#c7c7d8}
[data-kind="button"]{display:inline-block;border:0;border-radius:8px;padding:12px 20px;background:#ff3399;color:#fff;font:600 14px "Space Grotesk",system-ui,sans-serif;cursor:default}
""".strip()


def _get_nodes(program: Program) -> list[dict[str, str | None]]:
    nodes: list[dict[str, str | None]] = []
    for statement in program.statements:
        if statement.kind != "web_node":
            continue
        tokens = statement.tokens
        kind = tokens[1].value.lower()
        parent_index = 3 if kind == "container" else 4
        has_parent = len(tokens) == (5 if kind == "container" else 6)
        nodes.append({
            "kind": kind,
            "id": tokens[2].value,
            "text": "" if kind == "container" else tokens[3].value,
            "parent": tokens[parent_index + 1].value if has_parent else None,
        })
    return nodes


def _node_html(node: dict[str, str | None], children: dict[str, list[dict[str, str | None]]], depth: int = 0) -> str:
    if depth > 12:
        return ""
    kind = node["kind"] or "paragraph"
    element_id = escape(node["id"] or "", quote=True)
    child_content = "".join(_node_html(child, children, depth + 1) for child in children.get(node["id"] or "", []))
    text = "" if kind == "container" else escape(node["text"] or "", quote=False)
    attributes = f'class="xenq-node" data-xenq-id="{element_id}" data-kind="{kind}"'
    if kind == "button":
        return f"<button type=\"button\" {attributes}>{text}{child_content}</button>"
    tag = TAGS[kind]
    return f"<{tag} {attributes}>{text}{child_content}</{tag}>"


def render_html(program: Program, styles: dict[str, dict[str, str]]) -> str:
    nodes = _get_nodes(program)
    by_id = {node["id"]: node for node in nodes}
    children: dict[str, list[dict[str, str | None]]] = {}
    roots: list[dict[str, str | None]] = []
    for node in nodes:
        parent = node["parent"]
        if parent and parent in by_id:
            children.setdefault(parent, []).append(node)
        else:
            roots.append(node)
    sections = "".join(_node_html(node, children) for node in roots)
    css_blocks: list[str] = []
    for target, declarations in styles.items():
        css = ";".join(f"{property_name}:{value}" for property_name, value in declarations.items())
        if target == "page":
            css_blocks.append(f".xenq-page{{{css}}}")
        else:
            css_blocks.append(f'[data-xenq-id="{escape(target, quote=True)}"]{{{css}}}')
    title = escape(program.title, quote=False)
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'none'; connect-src 'none'; img-src data:; style-src 'unsafe-inline'; font-src 'none">
<title>{title}</title><style>{BASE_CSS}\n{''.join(css_blocks)}</style></head>
<body><main class="xenq-page">{sections}</main></body></html>'''
