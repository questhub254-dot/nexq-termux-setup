"""Validated XENQ PAINT compiler; emits only whitelisted CSS values."""

from __future__ import annotations

import re

from .lexer import Token
from .model import Diagnostic, Program, Statement

COLORS = {"black", "white", "red", "green", "blue", "yellow", "orange", "purple", "pink", "gray", "grey", "transparent"}
FONTS = {
    "Orbitron": 'Orbitron, "Space Grotesk", sans-serif',
    "Space Grotesk": '"Space Grotesk", sans-serif',
    "DM Mono": '"DM Mono", monospace',
    "Arial": "Arial, sans-serif", "Georgia": "Georgia, serif",
    "system-ui": "system-ui, sans-serif", "sans-serif": "sans-serif",
    "serif": "serif", "monospace": "monospace",
}
PROPERTIES = {
    "rang": "color", "back": "background-color", "size": "font-size", "font": "font-family",
    "align": "text-align", "glow": "text-shadow", "bord": "border", "width": "width",
    "height": "height", "round": "border-radius", "opacity": "opacity", "shadow": "box-shadow",
    "display": "display", "position": "position",
}


def _paint_error(program: Program, statement: Statement, message: str, severity: str = "error") -> None:
    first = statement.tokens[0]
    program.diagnostics.append(Diagnostic(statement.line, first.column, message, "paint", severity))


def _color(token: Token | None) -> str | None:
    if token is None or not token.quoted:
        return None
    if re.fullmatch(r"#(?:[\da-fA-F]{3}|[\da-fA-F]{4}|[\da-fA-F]{6}|[\da-fA-F]{8})", token.value):
        return token.value.lower()
    return token.value.lower() if token.value.lower() in COLORS else None


def _number(token: Token | None, minimum: float, maximum: float) -> float | None:
    if token is None or token.quoted or not re.fullmatch(r"-?\d+(?:\.\d+)?", token.value):
        return None
    value = float(token.value)
    return value if minimum <= value <= maximum else None


def _px(value: float) -> str:
    return f"{int(value) if value.is_integer() else value:g}px"


def compile_paint(program: Program) -> dict[str, dict[str, str]]:
    targets = {"page"}
    for statement in program.statements:
        if statement.kind == "web_node":
            targets.add(statement.tokens[2].value)  # type: ignore[union-attr]
        elif statement.kind == "web_page":
            targets.add(statement.tokens[2].value)  # type: ignore[union-attr]
    styles: dict[str, dict[str, str]] = {}
    assigned: dict[tuple[str, str], int] = {}

    for statement in program.statements:
        if statement.kind != "paint":
            continue
        tokens = statement.tokens
        verb = tokens[0].value.lower()  # type: ignore[union-attr]
        args: tuple[Token, ...] = tokens[1:]  # type: ignore[assignment]
        target = "page"
        value: str | None = None
        property_name = PROPERTIES.get(verb)
        expected = ""

        if verb == "back" and len(args) == 1:
            color_token = args[0]
            expected = 'a quoted safe color, e.g. "#ff3399"'
            value = _color(color_token)
        else:
            if not args:
                _paint_error(program, statement, f"Use `{verb} target value` with the documented PAINT arguments.")
                continue
            target_token = args[0]
            target = target_token.value
            if target_token.quoted or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,47}", target):
                _paint_error(program, statement, "Target must be a declared element ID.")
                continue
            if target not in targets:
                _paint_error(program, statement, f'Unknown target "{target}". Declare the WEB element first.')
                continue
            value_token = args[1] if len(args) > 1 else None
            if verb in {"rang", "back", "glow", "shadow", "bord"}:
                color = _color(value_token)
                if verb in {"rang", "back"}:
                    expected = 'a quoted safe color, e.g. "#ff3399"'
                    value = color
                elif verb in {"glow", "shadow"}:
                    blur = _number(args[2], 0, 100) if len(args) == 3 else 18.0
                    expected = 'a quoted safe color and optional blur from 0 to 100'
                    if color is not None and blur is not None:
                        value = f"0 0 {_px(blur)} {color}"
                    property_name = "text-shadow" if verb == "glow" else "box-shadow"
                else:
                    border_width = _number(args[2], 0, 20) if len(args) == 3 else 1.0
                    expected = 'a quoted safe color and optional border width from 0 to 20'
                    if color is not None and border_width is not None:
                        value = f"{_px(border_width)} solid {color}"
                    property_name = "border"
            elif verb == "size":
                number = _number(value_token, 1, 160)
                expected = "a size from 1 to 160 pixels"
                value = _px(number) if number is not None else None
            elif verb == "font":
                expected = "a supported quoted font: " + ", ".join(FONTS)
                value = FONTS.get(value_token.value) if value_token and value_token.quoted else None
            elif verb == "align":
                expected = "left, center, right, or justify"
                value = value_token.value if value_token and not value_token.quoted and value_token.value in {"left", "center", "right", "justify"} else None
            elif verb == "space":
                space_kind = args[1].value if len(args) == 3 and not args[1].quoted else "margin"
                number_token = args[2] if len(args) == 3 else value_token
                number = _number(number_token, 0, 500)
                expected = "an optional margin, padding, or gap and a number from 0 to 500"
                property_name = {"margin": "margin-bottom", "padding": "padding", "gap": "gap"}.get(space_kind, "")
                value = _px(number) if number is not None and (len(args) != 3 or not args[1].quoted) else None
            elif verb in {"width", "height"}:
                expected = "auto, 0 to 2000 pixels, or a percentage from 0% to 100%"
                if value_token and not value_token.quoted:
                    if value_token.value == "auto":
                        value = "auto"
                    elif re.fullmatch(r"\d+(?:\.\d+)?%", value_token.value) and float(value_token.value[:-1]) <= 100:
                        value = value_token.value
                    else:
                        number = _number(value_token, 0, 2000)
                        value = _px(number) if number is not None else None
            elif verb == "round":
                number = _number(value_token, 0, 100)
                expected = "a radius from 0 to 100 pixels"
                property_name = "border-radius"
                value = _px(number) if number is not None else None
            elif verb == "opacity":
                number = _number(value_token, 0, 1)
                expected = "a number from 0 to 1"
                value = str(number) if number is not None else None
            elif verb == "display":
                expected = "block, inline, inline-block, flex, grid, or none"
                value = value_token.value if value_token and not value_token.quoted and value_token.value in {"block", "inline", "inline-block", "flex", "grid", "none"} else None
            elif verb == "position":
                expected = "static, relative, absolute, or sticky"
                value = value_token.value if value_token and not value_token.quoted and value_token.value in {"static", "relative", "absolute", "sticky"} else None

        expected_args = {
            "back": (1, 2), "space": (2, 3), "glow": (2, 3), "shadow": (2, 3), "bord": (2, 3),
        }.get(verb, (2, 2))
        if len(args) not in expected_args:
            _paint_error(program, statement, f"Invalid argument count; expected {expected}.")
            continue
        if value is None or not property_name:
            _paint_error(program, statement, f"Invalid value; expected {expected}.")
            continue
        key = (target, property_name)
        if key in assigned:
            _paint_error(program, statement, f"{property_name} replaces the value set on line {assigned[key]}; last valid value wins.", "warning")
        assigned[key] = statement.line
        styles.setdefault(target, {})[property_name] = value
    return styles
