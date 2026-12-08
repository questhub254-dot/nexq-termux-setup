"""XENQ source checking and execution for the supported language subset."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .model import Diagnostic, Program
from .paint import compile_paint
from .parser import parse

MAX_OUTPUT_LINES = 1_000
MAX_SOURCE_CHARS = 250_000


@dataclass
class ExecutionResult:
    program: Program
    output: list[str]
    styles: dict[str, dict[str, str]]

    @property
    def errors(self) -> list[Diagnostic]:
        return [item for item in self.program.diagnostics if item.severity == "error"]

    @property
    def warnings(self) -> list[Diagnostic]:
        return [item for item in self.program.diagnostics if item.severity == "warning"]

    @property
    def has_web(self) -> bool:
        return any(statement.kind == "web_node" for statement in self.program.statements)


def check_source(source: str) -> ExecutionResult:
    program = parse(source)
    styles = compile_paint(program)
    return ExecutionResult(program, [], styles)


def execute_source(source: str) -> ExecutionResult:
    program = parse(source)
    styles = compile_paint(program)
    variables: dict[str, str | int | float | bool] = {}
    output: list[str] = []
    for statement in program.statements:
        if statement.kind == "declare":
            tokens = statement.tokens
            name, type_name, raw = tokens[1].value, tokens[3].value, tokens[5]
            if type_name == "Text":
                value: str | int | float | bool = raw.value
            elif type_name == "Int":
                value = int(raw.value)
            elif type_name == "Float":
                value = float(raw.value)
            else:
                value = raw.value == "true"
            variables[name] = value
        elif statement.kind == "output":
            fragments: list[str] = []
            for token in statement.tokens[2:-1]:
                if token.quoted:
                    fragments.append(token.value)
                elif token.value in variables:
                    fragments.append(str(variables[token.value]))
                else:
                    fragments.append(token.value)
            if len(output) >= MAX_OUTPUT_LINES:
                program.diagnostics.append(Diagnostic(statement.line, statement.tokens[0].column, f"Output is limited to {MAX_OUTPUT_LINES:,} lines."))
                break
            output.append("".join(fragments))
    return ExecutionResult(program, output, styles)


def read_source_file(path: Path) -> str:
    """Read a bounded UTF-8 .xq file without changing it."""
    if path.suffix.lower() != ".xq":
        raise ValueError("XENQ source files must use the .xq extension.")
    if not path.is_file():
        raise FileNotFoundError(path)
    try:
        with path.open("r", encoding="utf-8") as source_file:
            content = source_file.read(MAX_SOURCE_CHARS + 1)
    except UnicodeDecodeError as error:
        raise ValueError(f"{path} is not valid UTF-8 XENQ source.") from error
    if len(content) > MAX_SOURCE_CHARS:
        raise ValueError(f"Source exceeds the {MAX_SOURCE_CHARS:,} character limit.")
    return content


def run_file(path: Path) -> ExecutionResult:
    """Read and run a regular .xq file without changing its contents."""
    return execute_source(read_source_file(path))
