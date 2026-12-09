"""Small typed syntax model for the supported XENQ runtime subset."""

from __future__ import annotations

from dataclasses import dataclass, field

from .lexer import Token


@dataclass(frozen=True)
class Diagnostic:
    line: int
    column: int
    message: str
    kind: str = "code"
    severity: str = "error"

    def __str__(self) -> str:
        return f"{self.kind.upper()} line {self.line}, column {self.column}: {self.message}"


@dataclass(frozen=True)
class Statement:
    kind: str
    line: int
    tokens: tuple[Token, ...]


@dataclass(frozen=True)
class WebPage:
    id: str
    title: str
    route: str
    line: int


@dataclass
class Program:
    statements: list[Statement] = field(default_factory=list)
    diagnostics: list[Diagnostic] = field(default_factory=list)
    title: str = "XENQ Website"
    pages: list[WebPage] = field(default_factory=list)
