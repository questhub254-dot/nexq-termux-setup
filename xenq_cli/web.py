"""Safe static HTML renderer for single- and multi-page XENQ WEB sites."""

from __future__ import annotations

import posixpath
from html import escape

from .model import Program, WebPage

TAGS = {"container": "section", "heading": "h1", "paragraph": "p", "button": "button", "link": "a"}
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
[data-kind="link"]{display:inline-block;padding:10px 12px;border-radius:8px;color:#55f6df;text-decoration:none}
[data-kind="link"]:hover{background:#172333}
.xenq-nav{display:flex;flex-wrap:wrap;gap:8px}
""".strip()


def _get_nodes(program: Program) -> list[dict[str, str | None]]:
    nodes: list[dict[str, str | None]] = []
    for statement in program.statements:
        if statement.kind != "web_node":
            continue
        tokens = statement.tokens
        kind = tokens[1].value.lower()
        if kind == "link":
            has_parent = len(tokens) == 8
            nodes.append({
                "kind": kind,
                "id": tokens[2].value,
                "text": tokens[3].value,
                "parent": tokens[7].value if has_parent else None,
                "destination": tokens[5].value,
            })
            continue
        parent_index = 3 if kind == "container" else 4
        has_parent = len(tokens) == (5 if kind == "container" else 6)
        nodes.append({
            "kind": kind,
            "id": tokens[2].value,
            "text": "" if kind == "container" else tokens[3].value,
            "parent": tokens[parent_index + 1].value if has_parent else None,
            "destination": None,
        })
    return nodes


def _page_for_node(node: dict[str, str | None], by_id: dict[str, dict[str, str | None]], page_ids: set[str]) -> str | None:
    parent = node["parent"]
    seen: set[str] = set()
    while parent and parent in by_id and parent not in seen:
        seen.add(parent)
        parent = by_id[parent]["parent"]
    return parent if parent in page_ids else None


def _node_html(
    node: dict[str, str | None],
    children: dict[str, list[dict[str, str | None]]],
    current_route: str,
    page_routes: dict[str, str],
    depth: int = 0,
) -> str:
    if depth > 12:
        return ""
    kind = node["kind"] or "paragraph"
    element_id = escape(node["id"] or "", quote=True)
    child_content = "".join(_node_html(child, children, current_route, page_routes, depth + 1) for child in children.get(node["id"] or "", []))
    text = "" if kind == "container" else escape(node["text"] or "", quote=False)
    attributes = f'class="xenq-node" data-xenq-id="{element_id}" data-kind="{kind}"'
    if kind == "link":
        destination = page_routes.get(node.get("destination") or "", "")
        href = posixpath.relpath(destination.lstrip("/") or ".", current_route or ".")
        if destination.endswith("/") and not href.endswith("/"):
            href += "/"
        return f'<a {attributes} href="{escape(href, quote=True)}">{text}{child_content}</a>'
    if kind == "button":
        return f"<button type=\"button\" {attributes}>{text}{child_content}</button>"
    tag = TAGS[kind]
    return f"<{tag} {attributes}>{text}{child_content}</{tag}>"


def _render_page(program: Program, styles: dict[str, dict[str, str]], page: WebPage | None,
                 nodes: list[dict[str, str | None]], route_id: str | None,
                 page_routes: dict[str, str], current_route: str) -> str:
    page_ids = {item.id for item in program.pages}
    by_id = {node["id"]: node for node in nodes}
    selected = [node for node in nodes if _page_for_node(node, by_id, page_ids) == route_id]
    selected_ids = {node["id"] for node in selected}
    children: dict[str, list[dict[str, str | None]]] = {}
    roots: list[dict[str, str | None]] = []
    for node in selected:
        parent = node["parent"]
        if parent in page_ids or (parent and parent not in selected_ids):
            node = {**node, "parent": None}
        if node["parent"] and node["parent"] in by_id:
            children.setdefault(node["parent"], []).append(node)
        else:
            roots.append(node)

    sections = "".join(_node_html(node, children, current_route, page_routes) for node in roots)
    css_blocks: list[str] = []
    combined_page_styles = {**styles.get("page", {}), **(styles.get(page.id, {}) if page else {})}
    if combined_page_styles:
        css_blocks.append(".xenq-page{" + ";".join(f"{key}:{value}" for key, value in combined_page_styles.items()) + "}")
    for target, declarations in styles.items():
        if target == "page" or target in page_ids or target not in selected_ids:
            continue
        css = ";".join(f"{property_name}:{value}" for property_name, value in declarations.items())
        if css:
            css_blocks.append(f'[data-xenq-id="{escape(target, quote=True)}"]{{{css}}}')
    title = escape(page.title if page else program.title, quote=False)
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'none'; connect-src 'none'; img-src data:; style-src 'unsafe-inline'; font-src 'none">
<title>{title}</title><style>{BASE_CSS}\n{''.join(css_blocks)}</style></head>
<body><main class="xenq-page">{sections}</main></body></html>'''


def render_site(program: Program, styles: dict[str, dict[str, str]]) -> dict[str, str]:
    """Render route -> HTML. Links are fixed internal anchors; no client JavaScript is used."""
    nodes = _get_nodes(program)
    if not program.pages:
        return {"/": _render_page(program, styles, None, nodes, None, {}, ".")}
    page_routes = {page.id: ("/" if index == 0 else f"/{page.route}/") for index, page in enumerate(program.pages)}
    routes: dict[str, str] = {}
    for index, page in enumerate(program.pages):
        route = page_routes[page.id]
        current_route = "." if index == 0 else page.route
        routes[route] = _render_page(program, styles, page, nodes, page.id, page_routes, current_route)
    return routes


def render_html(program: Program, styles: dict[str, dict[str, str]]) -> str:
    """Backward-compatible single-document renderer (first route for multi-page sites)."""
    return next(iter(render_site(program, styles).values()))
