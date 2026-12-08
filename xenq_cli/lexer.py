"""Tokenizer shared by the XENQ CLI parser and diagnostics."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Token:
    value: str
    quoted: bool
    column: int


class LexError(ValueError):
    def __init__(self, message: str, column: int) -> None:
        super().__init__(message)
        self.column = column


def tokenize(line: str) -> list[Token]:
    """Split one XENQ source line into quoted and bare tokens."""
    tokens: list[Token] = []
    index = 0
    while index < len(line):
        if line[index].isspace():
            index += 1
            continue
        if line.startswith("//", index):
            break
        column = index + 1
        if line[index] == ":":
            tokens.append(Token(":", False, column))
            index += 1
            continue
        if line[index] in ('"', "'"):
            quote = line[index]
            index += 1
            value: list[str] = []
            while index < len(line) and line[index] != quote:
                char = line[index]
                if char == "\\":
                    index += 1
                    if index >= len(line):
                        raise LexError(f"Unclosed string beginning at column {column}.", column)
                    escaped = line[index]
                    value.append({"n": "\n", "r": "\r", "t": "\t"}.get(escaped, escaped))
                else:
                    value.append(char)
                index += 1
            if index >= len(line):
                raise LexError(f"Unclosed string beginning at column {column}.", column)
            index += 1
            tokens.append(Token("".join(value), True, column))
            if index < len(line) and not line[index].isspace() and not line.startswith("//", index):
                raise LexError(f"Expected whitespace after the string at column {index + 1}.", index + 1)
            continue
        start = index
        while index < len(line) and not line[index].isspace() and line[index] != ":" and not line.startswith("//", index):
            index += 1
        tokens.append(Token(line[start:index], False, column))
    return tokens
